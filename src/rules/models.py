"""
医保规则数据模型
定义规则节点、规则边、扣款原因枚举、申诉类型枚举
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any


class RuleNodeType(Enum):
    """规则节点类型"""
    ICD_DIAGNOSIS = "icd_diagnosis"       # ICD诊断编码
    SURGERY_OPERATION = "surgery_operation"  # 手术操作编码
    DRUG_INDICATION = "drug_indication"    # 药品适应证
    EXAM_ITEM = "exam_item"              # 检查项目
    NURSING_ITEM = "nursing_item"        # 护理项目
    MATERIAL_ITEM = "material_item"       # 材料项目
    AGE_CONDITION = "age_condition"       # 年龄条件
    GENDER_CONDITION = "gender_condition"  # 性别条件
    VISIT_TYPE = "visit_type"             # 就诊类型
    DEPARTMENT = "department"            # 科室
    DRG_GROUP = "drg_group"              # DRG分组
    CUSTOM = "custom"                    # 自定义规则


class RelationType(Enum):
    """规则边关系类型"""
    REQUIRES = "requires"      # 依赖关系：A需要B
    MUTEX = "mutex"           # 互斥关系：A与B互斥
    TRIGGER = "trigger"       # 触发关系：A触发B
    CAUSES = "causes"          # 因果关系：A导致B


class DeductionCause(Enum):
    """扣款原因枚举"""
    DRG_GROUP_ERROR = "drg_group_error"              # DRG分组错误
    DIAGNOSIS_MISMATCH = "diagnosis_mismatch"       # 诊断不匹配
    SURGERY_CODE_MISSING = "surgery_code_missing"   # 手术编码缺失
    DRUG_INDICATION_ERROR = "drug_indication_error" # 药品适应证不符
    OVER_LIMIT_EXAM = "over_limit_exam"            # 超限检查
    OVER_TREATMENT = "over_treatment"               # 过度医疗
    DUPLICATE_BILLING = "duplicate_billing"         # 重复计费
    WRONG_DEPT = "wrong_dept"                      # 科室错误
    AGE_MISMATCH = "age_mismatch"                  # 年龄不符
    GENDER_MISMATCH = "gender_mismatch"            # 性别不符
    DATA_INCOMPLETE = "data_incomplete"             # 数据不完整
    POLICY_VIOLATION = "policy_violation"           # 违反政策


class AppealType(Enum):
    """申诉类型枚举"""
    SUPPLEMENT_MATERIAL = "supplement_material"     # 补充材料
    RECLASSIFICATION = "reclassification"         # 重新分类
    EXPLANATION = "explanation"                   # 说明辩解
    DATA_CORRECTION = "data_correction"           # 数据更正
    APPEAL_REVIEW = "appeal_review"              # 申诉复查
    SECOND_REVIEW = "second_review"               # 二次申诉


@dataclass
class RuleNode:
    """
    规则节点
    表示医保审核规则中的一个条件节点
    """
    id: str
    type: RuleNodeType
    description: str
    conditions: Dict[str, Any] = field(default_factory=dict)
    exclusions: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """验证节点数据"""
        if not self.id:
            raise ValueError("规则节点ID不能为空")
        if not self.description:
            raise ValueError("规则节点描述不能为空")

    def matches(self, record) -> bool:
        """
        检查记录是否匹配此规则节点
        这是一个基类方法，子类可以override实现具体匹配逻辑
        """
        return False

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "type": self.type.value,
            "description": self.description,
            "conditions": self.conditions,
            "exclusions": self.exclusions,
            "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RuleNode':
        """从字典创建"""
        node_type = RuleNodeType(data.get("type", "custom"))
        return cls(
            id=data["id"],
            type=node_type,
            description=data["description"],
            conditions=data.get("conditions", {}),
            exclusions=data.get("exclusions", []),
            metadata=data.get("metadata", {})
        )


@dataclass
class RuleEdge:
    """
    规则边
    表示两个规则节点之间的关系
    """
    source_id: str
    target_id: str
    relation_type: RelationType
    weight: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """验证边数据"""
        if not self.source_id:
            raise ValueError("源节点ID不能为空")
        if not self.target_id:
            raise ValueError("目标节点ID不能为空")
        if self.source_id == self.target_id:
            raise ValueError("源节点和目标节点不能相同")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "relation_type": self.relation_type.value,
            "weight": self.weight,
            "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RuleEdge':
        """从字典创建"""
        return cls(
            source_id=data["source_id"],
            target_id=data["target_id"],
            relation_type=RelationType(data.get("relation_type", "requires")),
            weight=data.get("weight", 1.0),
            metadata=data.get("metadata", {})
        )


@dataclass
class RuleGraph:
    """
    规则图
    包含所有规则节点和边的有向图结构
    """
    nodes: Dict[str, RuleNode] = field(default_factory=dict)
    edges: List[RuleEdge] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_node(self, node: RuleNode) -> None:
        """添加节点"""
        if node.id in self.nodes:
            raise ValueError(f"节点ID {node.id} 已存在")
        self.nodes[node.id] = node

    def add_edge(self, edge: RuleEdge) -> None:
        """添加边"""
        if edge.source_id not in self.nodes:
            raise ValueError(f"源节点 {edge.source_id} 不存在")
        if edge.target_id not in self.nodes:
            raise ValueError(f"目标节点 {edge.target_id} 不存在")
        self.edges.append(edge)

    def get_node(self, node_id: str) -> Optional[RuleNode]:
        """获取节点"""
        return self.nodes.get(node_id)

    def get_outgoing_edges(self, node_id: str) -> List[RuleEdge]:
        """获取从指定节点出发的边"""
        return [e for e in self.edges if e.source_id == node_id]

    def get_incoming_edges(self, node_id: str) -> List[RuleEdge]:
        """获取指向指定节点的边"""
        return [e for e in self.edges if e.target_id == node_id]

    def get_successors(self, node_id: str) -> List[str]:
        """获取后续节点ID列表"""
        return [e.target_id for e in self.get_outgoing_edges(node_id)]

    def get_predecessors(self, node_id: str) -> List[str]:
        """获取前驱节点ID列表"""
        return [e.source_id for e in self.get_incoming_edges(node_id)]

    def validate(self) -> List[str]:
        """
        验证图的完整性和一致性
        返回错误列表，空列表表示验证通过
        """
        errors = []

        # 检查孤立节点
        connected_nodes = set()
        for edge in self.edges:
            connected_nodes.add(edge.source_id)
            connected_nodes.add(edge.target_id)

        for node_id in self.nodes:
            if node_id not in connected_nodes:
                errors.append(f"孤立节点: {node_id}")

        # 检查自环
        for edge in self.edges:
            if edge.source_id == edge.target_id:
                errors.append(f"自环边: {edge.source_id}")

        return errors

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "nodes": {node_id: node.to_dict() for node_id, node in self.nodes.items()},
            "edges": [edge.to_dict() for edge in self.edges],
            "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RuleGraph':
        """从字典创建"""
        nodes = {
            node_id: RuleNode.from_dict(node_data)
            for node_id, node_data in data.get("nodes", {}).items()
        }
        edges = [RuleEdge.from_dict(edge_data) for edge_data in data.get("edges", [])]
        return cls(
            nodes=nodes,
            edges=edges,
            metadata=data.get("metadata", {})
        )


