"""申诉优先级排序器测试"""
import pytest
from src.engine.appeal_prioritizer import AppealPrioritizer, AppealItem
from src.engine.deduction_record import DeductionRecord


class TestAppealPrioritizer:
    """申诉优先级排序器测试"""

    def test_calculate_priority_score_basic(self):
        """基本优先级评分计算"""
        prioritizer = AppealPrioritizer()

        # 高金额、高成功率、少补充字段 -> 高分
        score1 = prioritizer.calculate_priority_score(10000, 0.9, 1)
        assert score1 > 80

        # 低金额、低成功率、多补充字段 -> 低分
        score2 = prioritizer.calculate_priority_score(100, 0.3, 3)
        assert score2 < 50

    def test_calculate_priority_score_weighted(self):
        """加权优先级评分"""
        weights = {"amount": 0.5, "success_rate": 0.3, "supplement": 0.2}
        prioritizer = AppealPrioritizer(weights=weights)

        score = prioritizer.calculate_priority_score(5000, 0.7, 2)

        assert 0 <= score <= 100

    def test_calculate_amount_score(self):
        """金额评分"""
        prioritizer = AppealPrioritizer()

        # 不同金额阈值
        assert prioritizer._calculate_amount_score(15000) == 100
        assert prioritizer._calculate_amount_score(7000) == 80
        assert prioritizer._calculate_amount_score(3000) == 60
        assert prioritizer._calculate_amount_score(800) == 20
        assert prioritizer._calculate_amount_score(0) == 0

    def test_prioritize_deductions_basic(self):
        """基本优先级排序"""
        prioritizer = AppealPrioritizer()

        deductions = [
            DeductionRecord(
                patient_id="P001",
                visit_id="V001",
                deduction_id="D001",
                drg_code="B36",
                surgery_codes=["47.01"],
                diagnosis_codes=["K35.0"],
                deduction_amount=5000.0,
                deduction_reason="DRG分组错误",
                hospital_dept="外科"
            ),
            DeductionRecord(
                patient_id="P002",
                visit_id="V002",
                deduction_id="D002",
                drg_code="B36",
                surgery_codes=["47.01"],
                diagnosis_codes=["K35.0"],
                deduction_amount=10000.0,
                deduction_reason="DRG分组错误",
                hospital_dept="内科"
            )
        ]

        # 只有一条分析结果
        analysis_results = {
            "D001": {
                "paths": [
                    {
                        "path_id": "path1",
                        "path_nodes": ["drg_1"],
                        "supplement_fields": [
                            {"field_name": "diagnosis_codes", "field_type": "icd_code", "reason": "需要补充诊断"}
                        ],
                        "estimated_success_rate": 0.75,
                        "priority_score": 80
                    }
                ]
            }
        }

        appeal_items = prioritizer.prioritize_deductions(deductions, analysis_results)

        assert len(appeal_items) == 2
        # D001 有分析结果且成功率较高（0.75），补充字段少（1个），应该排在前面
        assert appeal_items[0].deduction_id == "D001"
        # D002 无分析结果，使用默认值，成功率低（0.3），补充字段多（5个），排在后面
        assert appeal_items[1].deduction_id == "D002"

    def test_prioritize_deductions_with_results(self):
        """有分析结果的优先级排序"""
        prioritizer = AppealPrioritizer()

        deductions = [
            DeductionRecord(
                patient_id="P001",
                visit_id="V001",
                deduction_id="D001",
                drg_code="B36",
                surgery_codes=["47.01"],
                diagnosis_codes=["K35.0"],
                deduction_amount=5000.0,
                deduction_reason="DRG分组错误",
                hospital_dept="外科"
            )
        ]

        analysis_results = {
            "D001": {
                "paths": [
                    {
                        "path_id": "path1",
                        "path_nodes": ["drg_1"],
                        "supplement_fields": [
                            {"field_name": "diagnosis_codes", "field_type": "icd_code", "reason": "需要补充诊断"}
                        ],
                        "estimated_success_rate": 0.75,
                        "priority_score": 80
                    }
                ]
            }
        }

        appeal_items = prioritizer.prioritize_deductions(deductions, analysis_results)

        assert len(appeal_items) == 1
        assert appeal_items[0].deduction_id == "D001"
        assert appeal_items[0].priority_score > 0
        assert appeal_items[0].estimated_success_rate == 0.75

    def test_prioritize_deductions_empty(self):
        """空扣款记录列表"""
        prioritizer = AppealPrioritizer()

        appeal_items = prioritizer.prioritize_deductions([], {})

        assert len(appeal_items) == 0

    def test_get_prioritized_list(self):
        """获取排序后的申诉列表"""
        prioritizer = AppealPrioritizer()

        deductions = [
            DeductionRecord(
                patient_id="P001",
                visit_id="V001",
                deduction_id="D001",
                drg_code="B36",
                surgery_codes=[],
                diagnosis_codes=[],
                deduction_amount=5000.0,
                deduction_reason="DRG分组错误",
                hospital_dept="外科"
            ),
            DeductionRecord(
                patient_id="P002",
                visit_id="V002",
                deduction_id="D002",
                drg_code="B36",
                surgery_codes=[],
                diagnosis_codes=[],
                deduction_amount=800.0,
                deduction_reason="手术编码缺失",
                hospital_dept="内科"
            )
        ]

        analysis_results = {
            "D001": {
                "paths": [
                    {
                        "path_id": "path1",
                        "path_nodes": ["drg_1"],
                        "supplement_fields": [],
                        "estimated_success_rate": 0.6,
                        "priority_score": 70
                    }
                ]
            }
        }

        result = prioritizer.get_prioritized_list(deductions, analysis_results)

        assert isinstance(result, list)
        assert len(result) == 2
        assert all(isinstance(item, dict) for item in result)

    def test_generate_html_inline(self):
        """生成内联 HTML 报告"""
        prioritizer = AppealPrioritizer()

        appeal_items = [
            AppealItem(
                deduction_id="D001",
                patient_id="P001",
                visit_id="V001",
                drg_code="B36",
                deduction_amount=5000.0,
                deduction_reason="DRG分组错误",
                hospital_dept="外科",
                priority_score=85.0,
                estimated_success_rate=0.75,
                supplement_count=2,
                supplement_fields=[
                    {"field_name": "diagnosis_codes", "field_type": "icd_code", "reason": "需要补充诊断"}
                ],
                best_path=None
            )
        ]

        html = prioritizer._generate_html_inline(appeal_items, "test_output.html")

        assert "医保扣款申诉优先级报告" in html
        assert "D001" in html
        assert "5000" in html or "5,000" in html

    def test_export_to_json(self, tmp_path):
        """导出为 JSON 文件"""
        prioritizer = AppealPrioritizer()

        appeal_items = [
            AppealItem(
                deduction_id="D001",
                patient_id="P001",
                visit_id="V001",
                drg_code="B36",
                deduction_amount=5000.0,
                deduction_reason="DRG分组错误",
                hospital_dept="外科",
                priority_score=85.0,
                estimated_success_rate=0.75,
                supplement_count=2,
                supplement_fields=[],
                best_path=None
            )
        ]

        output_file = tmp_path / "appeals.json"
        result = prioritizer.export_to_json(appeal_items, str(output_file))

        assert output_file.exists()

        import json
        with open(output_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["total_count"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["deduction_id"] == "D001"

    def test_appeal_item_to_dict(self):
        """申诉项转字典"""
        item = AppealItem(
            deduction_id="D001",
            patient_id="P001",
            visit_id="V001",
            drg_code="B36",
            deduction_amount=5000.0,
            deduction_reason="DRG分组错误",
            hospital_dept="外科",
            priority_score=85.0,
            estimated_success_rate=0.75,
            supplement_count=2,
            supplement_fields=[],
            best_path=None
        )

        item_dict = item.to_dict()

        assert item_dict["deduction_id"] == "D001"
        assert item_dict["priority_score"] == 85.0
        assert item_dict["estimated_success_rate"] == 0.75

    def test_sorting_by_priority_score(self):
        """按优先级评分排序"""
        prioritizer = AppealPrioritizer()

        deductions = [
            DeductionRecord(
                patient_id="P001",
                visit_id="V001",
                deduction_id="D001",
                drg_code="B36",
                surgery_codes=[],
                diagnosis_codes=[],
                deduction_amount=1000.0,
                deduction_reason="DRG分组错误",
                hospital_dept="外科"
            ),
            DeductionRecord(
                patient_id="P002",
                visit_id="V002",
                deduction_id="D002",
                drg_code="B36",
                surgery_codes=[],
                diagnosis_codes=[],
                deduction_amount=5000.0,
                deduction_reason="DRG分组错误",
                hospital_dept="内科"
            ),
            DeductionRecord(
                patient_id="P003",
                visit_id="V003",
                deduction_id="D003",
                drg_code="B36",
                surgery_codes=[],
                diagnosis_codes=[],
                deduction_amount=10000.0,
                deduction_reason="DRG分组错误",
                hospital_dept="儿科"
            )
        ]

        # 只有 D003 有完整分析结果和高分
        analysis_results = {
            "D003": {
                "paths": [
                    {
                        "path_id": "path3",
                        "path_nodes": ["drg_1"],
                        "supplement_fields": [],
                        "estimated_success_rate": 0.9,
                        "priority_score": 95
                    }
                ]
            }
        }

        appeal_items = prioritizer.prioritize_deductions(deductions, analysis_results)

        # 按优先级降序排列
        scores = [item.priority_score for item in appeal_items]
        assert scores == sorted(scores, reverse=True)