"""
LLM 申诉草稿生成器
将补充字段清单转化为自然语言申诉材料初稿
支持 Claude/OpenAI，降级为模板模式
"""
import os
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass


@dataclass
class AppealDraftRequest:
    """申诉草稿请求"""
    deduction_id: str
    patient_id: str
    visit_id: str
    drg_code: str
    deduction_amount: float
    deduction_reason: str
    hospital_dept: str
    supplement_fields: List[Dict[str, Any]]
    best_path: Optional[Dict[str, Any]] = None


@dataclass
class AppealDraftResult:
    """申诉草稿结果"""
    success: bool
    draft_content: str
    mode: str  # "llm" or "template"
    error: Optional[str] = None


class LLMWriter:
    """
    LLM 申诉草稿生成器
    支持 Claude API 和 OpenAI API，降级为模板模式
    """

    # 支持的 LLM 提供商
    PROVIDER_CLAUDE = "claude"
    PROVIDER_OPENAI = "openai"
    PROVIDER_TEMPLATE = "template"

    # 默认 API 端点
    CLAUDE_API_URL = "https://api.anthropic.com/v1/messages"
    OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"

    def __init__(self, provider: str = None, api_key: str = None):
        """
        初始化 LLM Writer

        Args:
            provider: LLM 提供商 ("claude", "openai", "template")
            api_key: API 密钥
        """
        self.provider = provider or self._detect_provider()
        self.api_key = api_key or os.getenv("LLM_API_KEY") or os.getenv("ANTHROPIC_API_KEY") or os.getenv("OPENAI_API_KEY")

    def _detect_provider(self) -> str:
        """检测可用的 LLM 提供商"""
        if os.getenv("ANTHROPIC_API_KEY"):
            return self.PROVIDER_CLAUDE
        elif os.getenv("OPENAI_API_KEY"):
            return self.PROVIDER_OPENAI
        return self.PROVIDER_TEMPLATE

    def generate_appeal_draft(self, request: AppealDraftRequest) -> AppealDraftResult:
        """
        生成申诉草稿

        Args:
            request: 申诉草稿请求

        Returns:
            申诉草稿结果
        """
        if self.provider == self.PROVIDER_CLAUDE:
            return self._generate_via_claude(request)
        elif self.provider == self.PROVIDER_OPENAI:
            return self._generate_via_openai(request)
        else:
            return self._generate_via_template(request)

    def _generate_via_claude(self, request: AppealDraftRequest) -> AppealDraftResult:
        """通过 Claude API 生成"""
        try:
            import httpx

            headers = {
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            }

            supplement_text = self._format_supplement_fields(request.supplement_fields)

            prompt = f"""请为以下医保扣款申诉生成申诉材料草稿。

扣款信息：
- 扣款ID：{request.deduction_id}
- 患者ID：{request.patient_id}
- 就诊ID：{request.visit_id}
- DRG编码：{request.drg_code}
- 扣款金额：¥{request.deduction_amount:.2f}
- 扣款原因：{request.deduction_reason}
- 科室：{request.hospital_dept}

需要补充的材料：
{supplement_text}

请生成一份正式、规范的申诉材料，包括：
1. 申诉标题
2. 申诉事实陈述
3. 补充材料说明
4. 申诉请求

格式要求：使用中文，医学术语准确，申诉理由充分。"""

            payload = {
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 2048,
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            }

            response = httpx.post(self.CLAUDE_API_URL, headers=headers, json=payload, timeout=30.0)
            response.raise_for_status()

            result = response.json()
            draft_content = result.get("content", [{}])[0].get("text", "")

            return AppealDraftResult(
                success=True,
                draft_content=draft_content,
                mode="claude"
            )

        except ImportError:
            return AppealDraftResult(
                success=False,
                draft_content="",
                mode="claude",
                error="httpx 库未安装，将使用模板模式"
            )
        except Exception as e:
            return AppealDraftResult(
                success=False,
                draft_content="",
                mode="claude",
                error=str(e)
            )

    def _generate_via_openai(self, request: AppealDraftRequest) -> AppealDraftResult:
        """通过 OpenAI API 生成"""
        try:
            import httpx

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "content-type": "application/json"
            }

            supplement_text = self._format_supplement_fields(request.supplement_fields)

            prompt = f"""请为以下医保扣款申诉生成申诉材料草稿。

扣款信息：
- 扣款ID：{request.deduction_id}
- 患者ID：{request.patient_id}
- 就诊ID：{request.visit_id}
- DRG编码：{request.drg_code}
- 扣款金额：¥{request.deduction_amount:.2f}
- 扣款原因：{request.deduction_reason}
- 科室：{request.hospital_dept}

需要补充的材料：
{supplement_text}

请生成一份正式、规范的申诉材料，包括：
1. 申诉标题
2. 申诉事实陈述
3. 补充材料说明
4. 申诉请求

格式要求：使用中文，医学术语准确，申诉理由充分。"""

            payload = {
                "model": "gpt-4o-mini",
                "max_tokens": 2048,
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            }

            response = httpx.post(self.OPENAI_API_URL, headers=headers, json=payload, timeout=30.0)
            response.raise_for_status()

            result = response.json()
            draft_content = result.get("choices", [{}])[0].get("message", {}).get("content", "")

            return AppealDraftResult(
                success=True,
                draft_content=draft_content,
                mode="openai"
            )

        except ImportError:
            return AppealDraftResult(
                success=False,
                draft_content="",
                mode="openai",
                error="httpx 库未安装，将使用模板模式"
            )
        except Exception as e:
            return AppealDraftResult(
                success=False,
                draft_content="",
                mode="openai",
                error=str(e)
            )

    def _generate_via_template(self, request: AppealDraftRequest) -> AppealDraftResult:
        """通过模板模式生成"""
        try:
            template_path = os.path.join(
                os.path.dirname(__file__),
                "..",
                "..",
                "templates",
                "appeal_draft_template.txt"
            )

            if os.path.exists(template_path):
                with open(template_path, "r", encoding="utf-8") as f:
                    template = f.read()
            else:
                template = self._get_default_template()

            from datetime import datetime
            supplement_text = self._format_supplement_fields(request.supplement_fields)

            draft_content = template.format(
                deduction_id=request.deduction_id,
                patient_id=request.patient_id,
                visit_id=request.visit_id,
                drg_code=request.drg_code,
                deduction_amount=request.deduction_amount,
                deduction_reason=request.deduction_reason,
                hospital_dept=request.hospital_dept,
                supplement_fields_text=supplement_text,
                supplement_count=len(request.supplement_fields),
                generated_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            )

            return AppealDraftResult(
                success=True,
                draft_content=draft_content,
                mode="template"
            )

        except Exception as e:
            return AppealDraftResult(
                success=False,
                draft_content="",
                mode="template",
                error=str(e)
            )

    def _format_supplement_fields(self, fields: List[Dict[str, Any]]) -> str:
        """格式化补充字段为文本"""
        if not fields:
            return "无"

        lines = []
        for i, field in enumerate(fields, 1):
            field_name = field.get("field_name", "未知字段")
            field_type = field.get("field_type", "")
            reason = field.get("reason", "")
            lines.append(f"{i}. {field_name}（{field_type}）: {reason}")

        return "\n".join(lines)

    def _get_default_template(self) -> str:
        """获取默认模板"""
        return """# 医保扣款申诉材料

## 申诉标题
关于患者 {patient_id} 就诊 {visit_id} 扣款 {deduction_id} 的申诉

## 基本信息
- 扣款ID：{deduction_id}
- 患者ID：{patient_id}
- 就诊ID：{visit_id}
- DRG编码：{drg_code}
- 扣款金额：¥{deduction_amount:.2f}
- 扣款原因：{deduction_reason}
- 科室：{hospital_dept}

## 申诉事实陈述
本案例涉及患者 {patient_id} 于就诊期间发生的医保扣款。经审核，扣款原因为 {deduction_reason}。经核实相关病历资料，认为存在补充说明的必要，特此提出申诉。

## 补充材料说明
需补充以下 {supplement_count} 项材料：
{supplement_fields_text}

## 申诉请求
1. 请重新审核上述扣款记录
2. 考虑补充材料后维持原 DRG 分组
3. 如有异议，请联系科室医保办协调处理

---
材料生成时间：{generated_time}
本材料由系统辅助生成，仅供参考使用。
"""


def generate_appeal_draft(
    deduction_id: str,
    patient_id: str,
    visit_id: str,
    drg_code: str,
    deduction_amount: float,
    deduction_reason: str,
    hospital_dept: str,
    supplement_fields: List[Dict[str, Any]],
    best_path: Dict[str, Any] = None
) -> AppealDraftResult:
    """
    便捷函数：生成申诉草稿

    Args:
        deduction_id: 扣款ID
        patient_id: 患者ID
        visit_id: 就诊ID
        drg_code: DRG编码
        deduction_amount: 扣款金额
        deduction_reason: 扣款原因
        hospital_dept: 科室
        supplement_fields: 补充字段列表
        best_path: 最佳路径

    Returns:
        申诉草稿结果
    """
    request = AppealDraftRequest(
        deduction_id=deduction_id,
        patient_id=patient_id,
        visit_id=visit_id,
        drg_code=drg_code,
        deduction_amount=deduction_amount,
        deduction_reason=deduction_reason,
        hospital_dept=hospital_dept,
        supplement_fields=supplement_fields,
        best_path=best_path
    )

    writer = LLMWriter()
    return writer.generate_appeal_draft(request)