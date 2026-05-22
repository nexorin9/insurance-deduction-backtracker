"""
反事实推理引擎
输入扣款记录和规则图，枚举所有「最小必要补充字段组合」
"""
from typing import List, Dict, Any, Set, Optional, Tuple
from dataclasses import dataclass, field
import copy

from src.rules.models import RuleGraph, RuleNode, RuleEdge, DeductionCause, RelationType
from src.engine.deduction_record import DeductionRecord


@dataclass
class SupplementField:
    """补充字段"""
    field_name: str
    field_type: str  # icd_code, surgery_code, drug_code, exam_code, description
    current_value: Any
    suggested_value: Any
    reason: str


@dataclass
class SupplementPath:
    """补充路径"""
    path_id: str
    path_nodes: List[str]  # 路径上的节点ID列表
    supplement_fields: List[SupplementField]
    priority_score: float
    estimated_success_rate: float  # 预估申诉成功率 0.0-1.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.path_id:
            self.path_id = f"path_{'-'.join(self.path_nodes[:3])}"


class CounterfactualEngine:
    """
    反事实推理引擎
    核心算法：枚举最小补充字段组合
    """

    MAX_DEPTH = 5  # 最大搜索深度
    MAX_PATHS = 100  # 最大路径数量
    MAX_SUPPLEMENTS_PER_PATH = 3  # 每条路径最大补充字段数

    def __init__(self, max_depth: int = None, max_paths: int = None, max_supplements: int = None):
        self.max_depth = max_depth or self.MAX_DEPTH
        self.max_paths = max_paths or self.MAX_PATHS
        self.max_supplements = max_supplements or self.MAX_SUPPLEMENTS_PER_PATH
        self._path_cache: Dict[str, List[SupplementPath]] = {}

    def enumerate_minimal_paths(
        self,
        deduction_record: DeductionRecord,
        rule_graph: RuleGraph
    ) -> List[SupplementPath]:
        """
        枚举最小补充路径

        算法思路：
        1. 根据扣款原因找到相关规则节点
        2. 从这些节点出发，反向追溯缺失的前提条件
        3. 对每条缺失的链条，生成对应的补充字段
        4. 按补充量和预估成功率排序
        """
        paths = []
        deduction_reason = deduction_record.deduction_reason.lower() if deduction_record.deduction_reason else ""

        # Step 1: 找到与扣款原因相关的规则节点
        relevant_nodes = self._find_relevant_nodes(deduction_record, rule_graph)

        if not relevant_nodes:
            # 如果没有找到相关节点，尝试通用推断
            relevant_nodes = self._infer_relevant_nodes(deduction_record, rule_graph)

        # Step 2: 对每个相关节点，逆向追溯缺失条件
        for node_id in relevant_nodes:
            node = rule_graph.get_node(node_id)
            if not node:
                continue

            # 查找该节点的所有前提依赖
            missing_dependencies = self._find_missing_dependencies(node_id, deduction_record, rule_graph)

            if missing_dependencies:
                # 生成补充路径
                path = self._create_supplement_path(
                    node_id,
                    missing_dependencies,
                    deduction_record,
                    rule_graph
                )
                if path:
                    paths.append(path)

        # Step 3: 去重和排序
        paths = self._deduplicate_and_rank(paths)

        # 限制路径数量
        return paths[:self.max_paths]

    def _find_relevant_nodes(
        self,
        deduction_record: DeductionRecord,
        rule_graph: RuleGraph
    ) -> List[str]:
        """根据扣款记录找到相关规则节点"""
        relevant = []

        # 根据 DRG 编码查找相关节点
        if deduction_record.drg_code:
            for node_id, node in rule_graph.nodes.items():
                if node.type.value == "drg_group":
                    if deduction_record.drg_code in node.conditions.get("codes", []):
                        relevant.append(node_id)
                    # 也检查描述中是否包含DRG代码
                    if deduction_record.drg_code in node.description:
                        relevant.append(node_id)

        # 根据诊断编码查找相关节点
        for diag_code in deduction_record.diagnosis_codes:
            for node_id, node in rule_graph.nodes.items():
                if node.type.value == "icd_diagnosis":
                    if diag_code in node.conditions.get("codes", []) or \
                       diag_code in node.description:
                        if node_id not in relevant:
                            relevant.append(node_id)

        # 根据手术编码查找相关节点
        for surgery_code in deduction_record.surgery_codes:
            for node_id, node in rule_graph.nodes.items():
                if node.type.value == "surgery_operation":
                    if surgery_code in node.conditions.get("codes", []) or \
                       surgery_code in node.description:
                        if node_id not in relevant:
                            relevant.append(node_id)

        return relevant

    def _infer_relevant_nodes(
        self,
        deduction_record: DeductionRecord,
        rule_graph: RuleGraph
    ) -> List[str]:
        """根据扣款原因推断相关节点"""
        relevant = []
        reason = deduction_record.deduction_reason.lower() if deduction_record.deduction_reason else ""

        # 根据扣款原因关键词匹配
        reason_keywords = {
            "drg": ["drg_group"],
            "分组": ["drg_group"],
            "诊断": ["icd_diagnosis"],
            "手术": ["surgery_operation"],
            "药品": ["drug_indication"],
            "适应证": ["drug_indication"],
            "检查": ["exam_item"],
            "材料": ["material_item"],
            "护理": ["nursing_item"],
            "年龄": ["age_condition"],
            "性别": ["gender_condition"],
            "科室": ["department"],
        }

        matched_types = set()
        for keyword, node_types in reason_keywords.items():
            if keyword in reason:
                matched_types.update(node_types)

        for node_id, node in rule_graph.nodes.items():
            if node.type.value in matched_types:
                relevant.append(node_id)

        return relevant[:10]  # 限制数量

    def _find_missing_dependencies(
        self,
        node_id: str,
        deduction_record: DeductionRecord,
        rule_graph: RuleGraph
    ) -> List[Tuple[str, SupplementField]]:
        """
        查找缺失的依赖关系
        返回：(目标节点ID, 建议的补充字段)
        """
        missing = []
        node = rule_graph.get_node(node_id)

        # 获取前驱节点（被依赖的节点）
        predecessors = rule_graph.get_predecessors(node_id)

        for pred_id in predecessors:
            pred_node = rule_graph.get_node(pred_id)
            if not pred_node:
                continue

            # 检查当前记录是否满足该前提条件
            satisfied = self._check_node_satisfied(pred_node, deduction_record)

            if not satisfied:
                # 生成补充建议
                supplement = self._generate_supplement_field(pred_node, deduction_record)
                missing.append((pred_id, supplement))

        # 检查互斥节点是否被触发
        mutex_nodes = []
        for edge in rule_graph.edges:
            if edge.source_id == node_id and edge.relation_type == RelationType.MUTEX:
                mutex_nodes.append(edge.target_id)
            elif edge.target_id == node_id and edge.relation_type == RelationType.MUTEX:
                mutex_nodes.append(edge.source_id)

        for mutex_id in mutex_nodes:
            mutex_node = rule_graph.get_node(mutex_id)
            if mutex_node and self._check_node_satisfied(mutex_node, deduction_record):
                # 互斥节点被满足了，说明存在冲突
                supplement = SupplementField(
                    field_name=f"mutex_conflict_{mutex_id}",
                    field_type="conflict_resolution",
                    current_value="satisfied",
                    suggested_value="should_not_satisfy",
                    reason=f"与节点 {node_id} 存在互斥关系，不应同时满足"
                )
                missing.append((mutex_id, supplement))

        return missing

    def _check_node_satisfied(self, node: RuleNode, deduction_record: DeductionRecord) -> bool:
        """检查规则节点是否被当前记录满足"""
        node_type = node.type.value

        if node_type == "icd_diagnosis":
            required_codes = node.conditions.get("codes", [])
            return any(diag in deduction_record.diagnosis_codes for diag in required_codes)

        elif node_type == "surgery_operation":
            required_codes = node.conditions.get("codes", [])
            return any(surg in deduction_record.surgery_codes for surg in required_codes)

        elif node_type == "age_condition":
            # 年龄条件需要记录中有年龄字段且在范围内
            # 当前 DeductionRecord 没有 age 字段，所以默认不满足
            # 实际使用时如果记录有时才检查范围
            if "age" not in deduction_record.__dict__ or deduction_record.__dict__.get("age") is None:
                return False
            return True

        elif node_type == "gender_condition":
            # 性别条件需要记录中有性别字段
            if "gender" not in deduction_record.__dict__ or deduction_record.__dict__.get("gender") is None:
                return False
            return True

        elif node_type == "drg_group":
            required_codes = node.conditions.get("codes", [])
            return deduction_record.drg_code in required_codes

        elif node_type == "drug_indication":
            # 药品适应证需要对应的诊断
            required_diagnoses = node.conditions.get("required_diagnoses", [])
            return any(diag in deduction_record.diagnosis_codes for diag in required_diagnoses)

        return False

    def _generate_supplement_field(
        self,
        node: RuleNode,
        deduction_record: DeductionRecord
    ) -> SupplementField:
        """为不满足的节点生成补充字段建议"""
        node_type = node.type.value

        if node_type == "icd_diagnosis":
            return SupplementField(
                field_name="diagnosis_codes",
                field_type="icd_code",
                current_value=deduction_record.diagnosis_codes,
                suggested_value=node.conditions.get("codes", ["需补充的ICD编码"]),
                reason=f"需要补充诊断编码：{node.description}"
            )

        elif node_type == "surgery_operation":
            return SupplementField(
                field_name="surgery_codes",
                field_type="surgery_code",
                current_value=deduction_record.surgery_codes,
                suggested_value=node.conditions.get("codes", ["需补充的手术编码"]),
                reason=f"需要补充手术操作编码：{node.description}"
            )

        elif node_type == "drug_indication":
            return SupplementField(
                field_name="drug_justification",
                field_type="description",
                current_value="",
                suggested_value="药品适应证说明",
                reason=f"需要补充药品适应证说明：{node.description}"
            )

        elif node_type == "age_condition":
            return SupplementField(
                field_name="patient_age",
                field_type="age",
                current_value="未知",
                suggested_value=node.conditions.get("age_range", "补充患者年龄"),
                reason=f"需要补充患者年龄信息：{node.description}"
            )

        elif node_type == "gender_condition":
            return SupplementField(
                field_name="patient_gender",
                field_type="gender",
                current_value="未知",
                suggested_value=node.conditions.get("gender", "补充患者性别"),
                reason=f"需要补充患者性别信息：{node.description}"
            )

        elif node_type == "drg_group":
            return SupplementField(
                field_name="drg_code",
                field_type="drg_code",
                current_value=deduction_record.drg_code,
                suggested_value=node.conditions.get("codes", [deduction_record.drg_code]),
                reason=f"需要核实 DRG 分组：{node.description}"
            )

        else:
            return SupplementField(
                field_name=f"field_{node.id}",
                field_type="custom",
                current_value="",
                suggested_value="待补充",
                reason=f"需要补充：{node.description}"
            )

    def _create_supplement_path(
        self,
        target_node_id: str,
        missing_dependencies: List[Tuple[str, SupplementField]],
        deduction_record: DeductionRecord,
        rule_graph: RuleGraph
    ) -> Optional[SupplementPath]:
        """创建一条补充路径"""
        if not missing_dependencies:
            return None

        path_nodes = [target_node_id]
        supplement_fields = []

        for dep_id, supplement in missing_dependencies:
            if dep_id not in path_nodes:
                path_nodes.append(dep_id)
            supplement_fields.append(supplement)

        # 限制补充字段数量
        if len(supplement_fields) > self.max_supplements:
            # 按优先级排序，保留最重要的
            supplement_fields = supplement_fields[:self.max_supplements]

        # 计算优先级评分
        priority_score = self._calculate_priority_score(
            len(supplement_fields),
            deduction_record.deduction_amount
        )

        # 估算成功率
        success_rate = self._estimate_success_rate(supplement_fields, rule_graph)

        return SupplementPath(
            path_id=f"path_{target_node_id}_{len(supplement_fields)}",
            path_nodes=path_nodes,
            supplement_fields=supplement_fields,
            priority_score=priority_score,
            estimated_success_rate=success_rate,
            metadata={
                "target_node": target_node_id,
                "deduction_id": deduction_record.deduction_id,
                "deduction_amount": deduction_record.deduction_amount
            }
        )

    def _calculate_priority_score(self, supplement_count: int, deduction_amount: float) -> float:
        """
        计算优先级评分
        补充字段越少、扣款金额越高，优先级越高
        """
        # 基础分 = 100 - 补充字段数 * 15 - 扣款金额（每千元扣1分）
        base_score = 100 - supplement_count * 15 - (deduction_amount / 1000)
        return max(0.0, min(100.0, base_score))

    def _estimate_success_rate(
        self,
        supplement_fields: List[SupplementField],
        rule_graph: RuleGraph
    ) -> float:
        """
        估算申诉成功率
        基于补充字段的完整度和规则复杂度
        """
        base_rate = 0.5

        # 补充字段越少，成功率越高（更容易准备完整）
        if len(supplement_fields) == 1:
            base_rate += 0.25
        elif len(supplement_fields) == 2:
            base_rate += 0.10
        elif len(supplement_fields) >= 3:
            base_rate -= 0.10

        # 检查是否有"冲突解决"类补充（有冲突时成功率降低）
        for field in supplement_fields:
            if "conflict" in field.field_type:
                base_rate -= 0.15

        return max(0.1, min(0.95, base_rate))

    def _deduplicate_and_rank(self, paths: List[SupplementPath]) -> List[SupplementPath]:
        """去重并按优先级排序"""
        # 按 (补充字段数, -优先级分数) 排序
        unique_paths: Dict[str, SupplementPath] = {}

        for path in paths:
            key = tuple(sorted(fs.field_name for fs in path.supplement_fields))
            if key not in unique_paths or path.priority_score > unique_paths[key].priority_score:
                unique_paths[key] = path

        sorted_paths = sorted(
            unique_paths.values(),
            key=lambda p: (len(p.supplement_fields), -p.priority_score)
        )

        return sorted_paths

    def analyze_and_explain(
        self,
        deduction_record: DeductionRecord,
        rule_graph: RuleGraph
    ) -> Dict[str, Any]:
        """
        综合分析扣款记录，生成详细分析报告
        """
        paths = self.enumerate_minimal_paths(deduction_record, rule_graph)

        return {
            "deduction_record_id": deduction_record.deduction_id,
            "deduction_reason": deduction_record.deduction_reason,
            "deduction_amount": deduction_record.deduction_amount,
            "analyzed_paths_count": len(paths),
            "paths": [self._path_to_dict(p) for p in paths],
            "best_path": self._path_to_dict(paths[0]) if paths else None,
            "summary": self._generate_summary(deduction_record, paths)
        }

    def _path_to_dict(self, path: SupplementPath) -> Dict[str, Any]:
        """将路径转换为字典"""
        return {
            "path_id": path.path_id,
            "path_nodes": path.path_nodes,
            "supplement_fields": [
                {
                    "field_name": f.field_name,
                    "field_type": f.field_type,
                    "current_value": str(f.current_value),
                    "suggested_value": str(f.suggested_value),
                    "reason": f.reason
                }
                for f in path.supplement_fields
            ],
            "priority_score": path.priority_score,
            "estimated_success_rate": path.estimated_success_rate
        }

    def _generate_summary(
        self,
        deduction_record: DeductionRecord,
        paths: List[SupplementPath]
    ) -> str:
        """生成分析摘要"""
        if not paths:
            return f"扣款记录 {deduction_record.deduction_id} 未发现明显缺失字段，建议进一步核查。"

        best_path = paths[0]
        field_names = [f.field_name for f in best_path.supplement_fields]

        summary = f"扣款记录 {deduction_record.deduction_id}（扣款金额：{deduction_record.deduction_amount}元）"
        summary += f"\n建议补充字段：{', '.join(field_names)}"
        summary += f"\n预估申诉成功率：{best_path.estimated_success_rate:.0%}"
        summary += f"\n优先级评分：{best_path.priority_score:.1f}/100"

        return summary