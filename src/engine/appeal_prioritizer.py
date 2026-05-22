"""
申诉优先级排序器
基于扣款金额、申诉成功率预估、补充字段数量，计算申诉优先级
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json

from src.engine.counterfactual_engine import SupplementPath, CounterfactualEngine
from src.engine.deduction_record import DeductionRecord


@dataclass
class AppealItem:
    """申诉项"""
    deduction_id: str
    patient_id: str
    visit_id: str
    drg_code: str
    deduction_amount: float
    deduction_reason: str
    hospital_dept: str
    priority_score: float
    estimated_success_rate: float
    supplement_count: int
    supplement_fields: List[Dict[str, Any]]
    best_path: Optional[Dict[str, Any]]
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "deduction_id": self.deduction_id,
            "patient_id": self.patient_id,
            "visit_id": self.visit_id,
            "drg_code": self.drg_code,
            "deduction_amount": self.deduction_amount,
            "deduction_reason": self.deduction_reason,
            "hospital_dept": self.hospital_dept,
            "priority_score": self.priority_score,
            "estimated_success_rate": self.estimated_success_rate,
            "supplement_count": self.supplement_count,
            "supplement_fields": self.supplement_fields,
            "best_path": self.best_path,
            "metadata": self.metadata
        }


class AppealPrioritizer:
    """
    申诉优先级排序器
    评分公式：priority_score = f(deduction_amount, expected_success_rate, supplement_count)
    """

    # 权重配置
    WEIGHT_AMOUNT = 0.4       # 扣款金额权重
    WEIGHT_SUCCESS_RATE = 0.3  # 成功率权重
    WEIGHT_SUPPLEMENT = 0.3    # 补充字段数量权重

    # 金额分段阈值
    AMOUNT_THRESHOLDS = [
        (10000, 100),   # 金额>=10000，满分100
        (5000, 80),     # 金额>=5000，80分
        (2000, 60),     # 金额>=2000，60分
        (1000, 40),     # 金额>=1000，40分
        (500, 20),      # 金额>=500，20分
        (0, 0)          # 其他，0分
    ]

    def __init__(self, weights: Dict[str, float] = None):
        """
        初始化排序器

        Args:
            weights: 权重配置，覆盖默认值
        """
        if weights:
            self.weight_amount = weights.get("amount", self.WEIGHT_AMOUNT)
            self.weight_success_rate = weights.get("success_rate", self.WEIGHT_SUCCESS_RATE)
            self.weight_supplement = weights.get("supplement", self.WEIGHT_SUPPLEMENT)
        else:
            self.weight_amount = self.WEIGHT_AMOUNT
            self.weight_success_rate = self.WEIGHT_SUCCESS_RATE
            self.weight_supplement = self.WEIGHT_SUPPLEMENT

    def calculate_priority_score(
        self,
        deduction_amount: float,
        estimated_success_rate: float,
        supplement_count: int
    ) -> float:
        """
        计算优先级评分

        公式：
        score = amount_score * weight_amount
              + success_rate_score * weight_success_rate
              + supplement_score * weight_supplement

        Args:
            deduction_amount: 扣款金额
            estimated_success_rate: 预估成功率 (0.0-1.0)
            supplement_count: 补充字段数量

        Returns:
            优先级评分 (0-100)
        """
        # 金额评分（金额越高分数越高）
        amount_score = self._calculate_amount_score(deduction_amount)

        # 成功率评分（成功率越高分数越高）
        success_rate_score = estimated_success_rate * 100

        # 补充字段评分（补充字段越少分数越高）
        supplement_score = max(0, 100 - supplement_count * 25)

        # 加权求和
        total_score = (
            amount_score * self.weight_amount +
            success_rate_score * self.weight_success_rate +
            supplement_score * self.weight_supplement
        )

        return round(min(100.0, max(0.0, total_score)), 2)

    def _calculate_amount_score(self, amount: float) -> float:
        """计算金额评分"""
        for threshold, score in self.AMOUNT_THRESHOLDS:
            if amount >= threshold:
                return score
        return 0.0

    def prioritize_deductions(
        self,
        deductions: List[DeductionRecord],
        analysis_results: Dict[str, Any]
    ) -> List[AppealItem]:
        """
        对扣款记录进行优先级排序

        Args:
            deductions: 扣款记录列表
            analysis_results: 分析结果字典，key 为 deduction_id

        Returns:
            按优先级排序的申诉项列表
        """
        appeal_items = []

        for deduction in deductions:
            deduction_id = deduction.deduction_id

            # 获取该扣款记录的分析结果
            result = analysis_results.get(deduction_id)

            if result and result.get("paths"):
                paths = result.get("paths", [])
                best_path = paths[0] if paths else None

                supplement_count = len(best_path.get("supplement_fields", [])) if best_path else 0
                estimated_success_rate = best_path.get("estimated_success_rate", 0.5) if best_path else 0.5

                # 计算优先级评分
                priority_score = self.calculate_priority_score(
                    deduction.deduction_amount,
                    estimated_success_rate,
                    supplement_count
                )

                appeal_item = AppealItem(
                    deduction_id=deduction_id,
                    patient_id=deduction.patient_id,
                    visit_id=deduction.visit_id,
                    drg_code=deduction.drg_code,
                    deduction_amount=deduction.deduction_amount,
                    deduction_reason=deduction.deduction_reason,
                    hospital_dept=deduction.hospital_dept,
                    priority_score=priority_score,
                    estimated_success_rate=estimated_success_rate,
                    supplement_count=supplement_count,
                    supplement_fields=best_path.get("supplement_fields", []) if best_path else [],
                    best_path=best_path,
                    metadata={
                        "deduction_reason": deduction.deduction_reason,
                        "generated_at": datetime.now().isoformat()
                    }
                )
            else:
                # 没有分析结果，使用默认评分
                # 使用较大的补充字段数作为默认值，但不是极端值（999会因惩罚系数导致分数过低）
                default_supplement_count = 5
                priority_score = self.calculate_priority_score(
                    deduction.deduction_amount,
                    0.3,  # 默认低成功率
                    default_supplement_count
                )

                appeal_item = AppealItem(
                    deduction_id=deduction_id,
                    patient_id=deduction.patient_id,
                    visit_id=deduction.visit_id,
                    drg_code=deduction.drg_code,
                    deduction_amount=deduction.deduction_amount,
                    deduction_reason=deduction.deduction_reason,
                    hospital_dept=deduction.hospital_dept,
                    priority_score=priority_score,
                    estimated_success_rate=0.3,
                    supplement_count=default_supplement_count,
                    supplement_fields=[],
                    best_path=None,
                    metadata={
                        "deduction_reason": deduction.deduction_reason,
                        "generated_at": datetime.now().isoformat(),
                        "no_analysis_result": True
                    }
                )

            appeal_items.append(appeal_item)

        # 按优先级评分降序排序
        return sorted(appeal_items, key=lambda x: -x.priority_score)

    def get_prioritized_list(
        self,
        deductions: List[DeductionRecord],
        analysis_results: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        获取排序后的申诉列表（字典形式）

        Args:
            deductions: 扣款记录列表
            analysis_results: 分析结果字典

        Returns:
            排序后的申诉列表
        """
        prioritized = self.prioritize_deductions(deductions, analysis_results)
        return [item.to_dict() for item in prioritized]

    def generate_html_report(
        self,
        appeal_items: List[AppealItem],
        output_path: str,
        template_path: str = None
    ) -> str:
        """
        生成 HTML 报告

        Args:
            appeal_items: 申诉项列表
            output_path: 输出文件路径
            template_path: 模板文件路径

        Returns:
            生成的 HTML 内容
        """
        if template_path:
            return self._generate_html_from_template(appeal_items, output_path, template_path)
        else:
            return self._generate_html_inline(appeal_items, output_path)

    def _generate_html_inline(self, appeal_items: List[AppealItem], output_path: str) -> str:
        """生成内联 HTML 报告"""
        total_amount = sum(item.deduction_amount for item in appeal_items)
        high_priority_count = sum(1 for item in appeal_items if item.priority_score >= 70)
        avg_success_rate = sum(item.estimated_success_rate for item in appeal_items) / len(appeal_items) if appeal_items else 0

        rows_html = ""
        for i, item in enumerate(appeal_items, 1):
            priority_class = "high" if item.priority_score >= 70 else "medium" if item.priority_score >= 40 else "low"
            success_rate_percent = item.estimated_success_rate * 100

            fields_html = ""
            for field in item.supplement_fields:
                fields_html += f"""
                <li class="field-item">
                    <span class="field-name">{field.get('field_name', '')}</span>
                    <span class="field-type">({field.get('field_type', '')})</span>
                    <span class="field-reason">{field.get('reason', '')}</span>
                </li>
                """

            rows_html += f"""
            <tr class="appeal-row {priority_class}">
                <td class="rank">{i}</td>
                <td class="deduction-id">{item.deduction_id}</td>
                <td class="patient-id">{item.patient_id}</td>
                <td class="dept">{item.hospital_dept}</td>
                <td class="amount">¥{item.deduction_amount:,.2f}</td>
                <td class="reason">{item.deduction_reason}</td>
                <td class="priority {priority_class}">{item.priority_score:.1f}</td>
                <td class="success-rate">{success_rate_percent:.0f}%</td>
                <td class="supplements">{item.supplement_count}</td>
                <td class="fields">
                    <ul class="fields-list">
                    {fields_html}
                    </ul>
                </td>
            </tr>
            """

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>医保扣款申诉优先级报告</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
        }}
        .header h1 {{
            font-size: 24px;
            margin-bottom: 10px;
        }}
        .stats {{
            display: flex;
            gap: 30px;
            margin-top: 15px;
        }}
        .stat-item {{
            background: rgba(255,255,255,0.2);
            padding: 10px 20px;
            border-radius: 6px;
        }}
        .stat-label {{
            font-size: 12px;
            opacity: 0.8;
        }}
        .stat-value {{
            font-size: 20px;
            font-weight: bold;
        }}
        .filters {{
            padding: 20px;
            background: #fafafa;
            border-bottom: 1px solid #eee;
        }}
        .filters label {{
            margin-right: 20px;
            font-size: 14px;
        }}
        .filters select {{
            padding: 6px 12px;
            border: 1px solid #ddd;
            border-radius: 4px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        th {{
            background: #f8f9fa;
            padding: 12px;
            text-align: left;
            font-size: 13px;
            color: #495057;
            border-bottom: 2px solid #dee2e6;
        }}
        td {{
            padding: 12px;
            border-bottom: 1px solid #eee;
            font-size: 14px;
        }}
        .appeal-row:hover {{
            background: #f8f9ff;
        }}
        .priority.high {{
            color: #dc3545;
            font-weight: bold;
        }}
        .priority.medium {{
            color: #fd7e14;
            font-weight: bold;
        }}
        .priority.low {{
            color: #28a745;
        }}
        .success-rate {{
            color: #28a745;
        }}
        .amount {{
            font-weight: 500;
            color: #333;
        }}
        .fields-list {{
            list-style: none;
            font-size: 12px;
        }}
        .field-item {{
            padding: 4px 0;
            border-bottom: 1px dashed #eee;
        }}
        .field-item:last-child {{
            border-bottom: none;
        }}
        .field-name {{
            font-weight: 500;
            color: #495057;
        }}
        .field-type {{
            color: #868e96;
            margin-left: 4px;
        }}
        .field-reason {{
            display: block;
            color: #868e96;
            font-size: 11px;
        }}
        .rank {{
            font-weight: bold;
            color: #667eea;
        }}
        .deduction-id {{
            font-family: monospace;
            color: #495057;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>医保扣款申诉优先级报告</h1>
            <p>生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <div class="stats">
                <div class="stat-item">
                    <div class="stat-label">申诉总数</div>
                    <div class="stat-value">{len(appeal_items)}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">高优先级</div>
                    <div class="stat-value">{high_priority_count}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">扣款总额</div>
                    <div class="stat-value">¥{total_amount:,.2f}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">平均成功率</div>
                    <div class="stat-value">{avg_success_rate*100:.1f}%</div>
                </div>
            </div>
        </div>
        <div class="filters">
            <label>
                <select onchange="filterTable(this.value)">
                    <option value="all">全部科室</option>
                    <option value="外科">外科</option>
                    <option value="内科">内科</option>
                    <option value="儿科">儿科</option>
                </select>
            </label>
        </div>
        <table id="appealTable">
            <thead>
                <tr>
                    <th>#</th>
                    <th>扣款ID</th>
                    <th>患者ID</th>
                    <th>科室</th>
                    <th>扣款金额</th>
                    <th>扣款原因</th>
                    <th>优先级</th>
                    <th>成功率</th>
                    <th>需补充</th>
                    <th>补充字段详情</th>
                </tr>
            </thead>
            <tbody>
                {rows_html}
            </tbody>
        </table>
    </div>
    <script>
        function filterTable(dept) {{
            const rows = document.querySelectorAll('.appeal-row');
            rows.forEach(row => {{
                if (dept === 'all' || row.querySelector('.dept').textContent === dept) {{
                    row.style.display = '';
                }} else {{
                    row.style.display = 'none';
                }}
            }});
        }}
    </script>
</body>
</html>"""

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)

        return html

    def _generate_html_from_template(
        self,
        appeal_items: List[AppealItem],
        output_path: str,
        template_path: str
    ) -> str:
        """从 Jinja2 模板生成 HTML 报告"""
        try:
            from jinja2 import Environment, FileSystemLoader
            import os

            template_dir = os.path.dirname(template_path)
            template_name = os.path.basename(template_path)

            env = Environment(loader=FileSystemLoader(template_dir))
            template = env.get_template(template_name)

            total_amount = sum(item.deduction_amount for item in appeal_items)
            high_priority_count = sum(1 for item in appeal_items if item.priority_score >= 70)

            html = template.render(
                appeal_items=appeal_items,
                total_count=len(appeal_items),
                high_priority_count=high_priority_count,
                total_amount=total_amount,
                generated_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            )

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(html)

            return html

        except ImportError:
            # Jinja2 未安装，回退到内联生成
            return self._generate_html_inline(appeal_items, output_path)
        except Exception as e:
            # 模板渲染失败，回退到内联生成
            return self._generate_html_inline(appeal_items, output_path)

    def export_to_json(self, appeal_items: List[AppealItem], output_path: str) -> str:
        """
        导出为 JSON 文件

        Args:
            appeal_items: 申诉项列表
            output_path: 输出文件路径

        Returns:
            JSON 文件路径
        """
        data = {
            "generated_at": datetime.now().isoformat(),
            "total_count": len(appeal_items),
            "items": [item.to_dict() for item in appeal_items]
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        return output_path