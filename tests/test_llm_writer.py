"""LLM Writer 单元测试"""
import pytest
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.engine.llm_writer import LLMWriter, AppealDraftRequest, AppealDraftResult


class TestLLMWriter:
    """LLM Writer 测试类"""

    def test_template_mode_detection(self):
        """测试模板模式检测"""
        # 在没有 API key 的情况下应该使用模板模式
        writer = LLMWriter(provider="template")
        assert writer.provider == "template"

    def test_format_supplement_fields_empty(self):
        """测试空补充字段格式化"""
        writer = LLMWriter(provider="template")
        result = writer._format_supplement_fields([])
        assert result == "无"

    def test_format_supplement_fields_with_data(self):
        """测试有数据的补充字段格式化"""
        writer = LLMWriter(provider="template")
        fields = [
            {"field_name": "手术记录", "field_type": "document", "reason": "缺少手术描述"},
            {"field_name": "体温单", "field_type": "vital_sign", "reason": "缺少入院后3天体温"}
        ]
        result = writer._format_supplement_fields(fields)
        assert "1. 手术记录（document）: 缺少手术描述" in result
        assert "2. 体温单（vital_sign）: 缺少入院后3天体温" in result

    def test_generate_appeal_draft_template_mode(self):
        """测试模板模式生成申诉草稿"""
        request = AppealDraftRequest(
            deduction_id="DED-2024-001",
            patient_id="P12345",
            visit_id="V98765",
            drg_code="F13A2",
            deduction_amount=3500.00,
            deduction_reason="DRG分组歧义-手术操作缺失",
            hospital_dept="外科",
            supplement_fields=[
                {"field_name": "手术记录", "field_type": "document", "reason": "缺少手术描述"}
            ]
        )

        writer = LLMWriter(provider="template")
        result = writer.generate_appeal_draft(request)

        assert result.success is True
        assert result.mode == "template"
        assert "DED-2024-001" in result.draft_content
        assert "P12345" in result.draft_content
        assert "F13A2" in result.draft_content
        assert "3500.00" in result.draft_content
        assert "外科" in result.draft_content

    def test_generate_appeal_draft_with_missing_fields(self):
        """测试缺失补充字段时生成申诉草稿"""
        request = AppealDraftRequest(
            deduction_id="DED-2024-002",
            patient_id="P54321",
            visit_id="V12345",
            drg_code="E11B3",
            deduction_amount=1800.00,
            deduction_reason="适应证不符",
            hospital_dept="内科",
            supplement_fields=[]
        )

        writer = LLMWriter(provider="template")
        result = writer.generate_appeal_draft(request)

        assert result.success is True
        assert result.mode == "template"
        assert "E11B3" in result.draft_content
        assert "1800.00" in result.draft_content

    def test_appeal_draft_request_dataclass(self):
        """测试 AppealDraftRequest 数据类"""
        request = AppealDraftRequest(
            deduction_id="D001",
            patient_id="P001",
            visit_id="V001",
            drg_code="DRG001",
            deduction_amount=1000.0,
            deduction_reason="测试原因",
            hospital_dept="测试科室",
            supplement_fields=[{"field_name": "test"}]
        )

        assert request.deduction_id == "D001"
        assert request.patient_id == "P001"
        assert request.deduction_amount == 1000.0

    def test_appeal_draft_result_dataclass(self):
        """测试 AppealDraftResult 数据类"""
        result = AppealDraftResult(
            success=True,
            draft_content="测试内容",
            mode="template"
        )

        assert result.success is True
        assert result.draft_content == "测试内容"
        assert result.mode == "template"
        assert result.error is None

    def test_appeal_draft_result_with_error(self):
        """测试带错误的 AppealDraftResult"""
        result = AppealDraftResult(
            success=False,
            draft_content="",
            mode="claude",
            error="API 调用失败"
        )

        assert result.success is False
        assert result.error == "API 调用失败"


class TestConvenienceFunction:
    """便捷函数测试"""

    def test_generate_appeal_draft_function(self):
        """测试 generate_appeal_draft 便捷函数"""
        from src.engine.llm_writer import generate_appeal_draft

        result = generate_appeal_draft(
            deduction_id="D002",
            patient_id="P002",
            visit_id="V002",
            drg_code="DRG002",
            deduction_amount=2000.0,
            deduction_reason="测试原因2",
            hospital_dept="测试科室2",
            supplement_fields=[]
        )

        assert result.success is True
        assert result.mode == "template"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])