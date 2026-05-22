"""
单元测试：医保规则数据模型
"""
import pytest
from src.rules.models import (
    RuleNode, RuleEdge, RuleGraph,
    RuleNodeType, RelationType,
    DeductionCause, AppealType
)


class TestRuleNode:
    """测试规则节点"""

    def test_create_rule_node(self):
        """测试创建规则节点"""
        node = RuleNode(
            id="node001",
            type=RuleNodeType.ICD_DIAGNOSIS,
            description="ICD-10 诊断编码规则",
            conditions={"code_prefix": "E11"},
            exclusions=["node002"]
        )
        assert node.id == "node001"
        assert node.type == RuleNodeType.ICD_DIAGNOSIS
        assert node.description == "ICD-10 诊断编码规则"
        assert node.conditions["code_prefix"] == "E11"
        assert "node002" in node.exclusions

    def test_rule_node_empty_id_raises(self):
        """测试空ID抛出异常"""
        with pytest.raises(ValueError, match="规则节点ID不能为空"):
            RuleNode(id="", type=RuleNodeType.CUSTOM, description="test")

    def test_rule_node_empty_description_raises(self):
        """测试空描述抛出异常"""
        with pytest.raises(ValueError, match="规则节点描述不能为空"):
            RuleNode(id="node001", type=RuleNodeType.CUSTOM, description="")

    def test_rule_node_to_dict(self):
        """测试节点转字典"""
        node = RuleNode(
            id="node001",
            type=RuleNodeType.DRUG_INDICATION,
            description="药品适应证规则",
            conditions={"drug_code": "ABC123"},
            metadata={"category": "antibiotic"}
        )
        node_dict = node.to_dict()
        assert node_dict["id"] == "node001"
        assert node_dict["type"] == "drug_indication"
        assert node_dict["conditions"]["drug_code"] == "ABC123"
        assert node_dict["metadata"]["category"] == "antibiotic"

    def test_rule_node_from_dict(self):
        """测试从字典创建节点"""
        data = {
            "id": "node002",
            "type": "surgery_operation",
            "description": "手术操作规则",
            "conditions": {"code": "XYZ789"},
            "exclusions": [],
            "metadata": {}
        }
        node = RuleNode.from_dict(data)
        assert node.id == "node002"
        assert node.type == RuleNodeType.SURGERY_OPERATION
        assert node.conditions["code"] == "XYZ789"


class TestRuleEdge:
    """测试规则边"""

    def test_create_rule_edge(self):
        """测试创建规则边"""
        edge = RuleEdge(
            source_id="node001",
            target_id="node002",
            relation_type=RelationType.REQUIRES,
            weight=1.5
        )
        assert edge.source_id == "node001"
        assert edge.target_id == "node002"
        assert edge.relation_type == RelationType.REQUIRES
        assert edge.weight == 1.5

    def test_rule_edge_same_node_raises(self):
        """测试相同节点ID抛出异常"""
        with pytest.raises(ValueError, match="源节点和目标节点不能相同"):
            RuleEdge(
                source_id="node001",
                target_id="node001",
                relation_type=RelationType.MUTEX
            )

    def test_rule_edge_to_dict(self):
        """测试边转字典"""
        edge = RuleEdge(
            source_id="node001",
            target_id="node002",
            relation_type=RelationType.MUTEX,
            weight=2.0
        )
        edge_dict = edge.to_dict()
        assert edge_dict["source_id"] == "node001"
        assert edge_dict["target_id"] == "node002"
        assert edge_dict["relation_type"] == "mutex"
        assert edge_dict["weight"] == 2.0

    def test_rule_edge_from_dict(self):
        """测试从字典创建边"""
        data = {
            "source_id": "node003",
            "target_id": "node004",
            "relation_type": "trigger",
            "weight": 1.0,
            "metadata": {}
        }
        edge = RuleEdge.from_dict(data)
        assert edge.source_id == "node003"
        assert edge.target_id == "node004"
        assert edge.relation_type == RelationType.TRIGGER


class TestRuleGraph:
    """测试规则图"""

    def test_create_rule_graph(self):
        """测试创建规则图"""
        graph = RuleGraph()
        assert len(graph.nodes) == 0
        assert len(graph.edges) == 0

    def test_add_node(self):
        """测试添加节点"""
        graph = RuleGraph()
        node = RuleNode(
            id="node001",
            type=RuleNodeType.ICD_DIAGNOSIS,
            description="测试节点"
        )
        graph.add_node(node)
        assert "node001" in graph.nodes
        assert graph.nodes["node001"] == node

    def test_add_duplicate_node_raises(self):
        """测试添加重复节点ID抛出异常"""
        graph = RuleGraph()
        node = RuleNode(
            id="node001",
            type=RuleNodeType.CUSTOM,
            description="测试节点"
        )
        graph.add_node(node)
        with pytest.raises(ValueError, match="节点ID node001 已存在"):
            graph.add_node(node)

    def test_add_edge(self):
        """测试添加边"""
        graph = RuleGraph()
        node1 = RuleNode(id="n1", type=RuleNodeType.CUSTOM, description="n1")
        node2 = RuleNode(id="n2", type=RuleNodeType.CUSTOM, description="n2")
        graph.add_node(node1)
        graph.add_node(node2)

        edge = RuleEdge(
            source_id="n1",
            target_id="n2",
            relation_type=RelationType.REQUIRES
        )
        graph.add_edge(edge)
        assert len(graph.edges) == 1
        assert graph.edges[0] == edge

    def test_add_edge_source_not_exists_raises(self):
        """测试添加边的源节点不存在时抛出异常"""
        graph = RuleGraph()
        node2 = RuleNode(id="n2", type=RuleNodeType.CUSTOM, description="n2")
        graph.add_node(node2)

        edge = RuleEdge(source_id="n1", target_id="n2", relation_type=RelationType.REQUIRES)
        with pytest.raises(ValueError, match="源节点 n1 不存在"):
            graph.add_edge(edge)

    def test_get_successors(self):
        """测试获取后续节点"""
        graph = RuleGraph()
        node1 = RuleNode(id="n1", type=RuleNodeType.CUSTOM, description="n1")
        node2 = RuleNode(id="n2", type=RuleNodeType.CUSTOM, description="n2")
        node3 = RuleNode(id="n3", type=RuleNodeType.CUSTOM, description="n3")
        graph.add_node(node1)
        graph.add_node(node2)
        graph.add_node(node3)

        graph.add_edge(RuleEdge("n1", "n2", RelationType.REQUIRES))
        graph.add_edge(RuleEdge("n1", "n3", RelationType.TRIGGER))

        successors = graph.get_successors("n1")
        assert "n2" in successors
        assert "n3" in successors
        assert len(successors) == 2

    def test_get_predecessors(self):
        """测试获取前驱节点"""
        graph = RuleGraph()
        node1 = RuleNode(id="n1", type=RuleNodeType.CUSTOM, description="n1")
        node2 = RuleNode(id="n2", type=RuleNodeType.CUSTOM, description="n2")
        graph.add_node(node1)
        graph.add_node(node2)

        graph.add_edge(RuleEdge("n1", "n2", RelationType.CAUSES))

        predecessors = graph.get_predecessors("n2")
        assert "n1" in predecessors

    def test_validate_isolated_node(self):
        """测试验证孤立节点"""
        graph = RuleGraph()
        node1 = RuleNode(id="n1", type=RuleNodeType.CUSTOM, description="n1")
        node2 = RuleNode(id="n2", type=RuleNodeType.CUSTOM, description="n2")
        node3 = RuleNode(id="n3", type=RuleNodeType.CUSTOM, description="n3")
        graph.add_node(node1)
        graph.add_node(node2)
        graph.add_node(node3)

        # n1 -> n3有边连接，n2是孤立节点
        graph.add_edge(RuleEdge("n1", "n3", RelationType.REQUIRES))

        errors = graph.validate()
        assert any("孤立节点: n2" in err for err in errors)

    def test_validate_self_loop(self):
        """测试自环无法被添加到图中（__post_init__防护）"""
        graph = RuleGraph()
        node1 = RuleNode(id="n1", type=RuleNodeType.CUSTOM, description="n1")
        graph.add_node(node1)
        # 自环边在构造时就抛出异常，add_edge不会执行
        with pytest.raises(ValueError, match="源节点和目标节点不能相同"):
            RuleEdge("n1", "n1", RelationType.MUTEX)
        # 验证通过：图中无自环
        errors = graph.validate()
        self_loop_errors = [err for err in errors if "自环" in err]
        assert len(self_loop_errors) == 0

    def test_graph_to_dict(self):
        """测试图转字典"""
        graph = RuleGraph()
        node = RuleNode(
            id="n1",
            type=RuleNodeType.ICD_DIAGNOSIS,
            description="测试"
        )
        graph.add_node(node)

        graph_dict = graph.to_dict()
        assert "n1" in graph_dict["nodes"]
        assert graph_dict["nodes"]["n1"]["type"] == "icd_diagnosis"

    def test_graph_from_dict(self):
        """测试从字典创建图"""
        data = {
            "nodes": {
                "n1": {
                    "id": "n1",
                    "type": "icd_diagnosis",
                    "description": "测试节点",
                    "conditions": {},
                    "exclusions": [],
                    "metadata": {}
                }
            },
            "edges": [],
            "metadata": {}
        }
        graph = RuleGraph.from_dict(data)
        assert "n1" in graph.nodes
        assert graph.nodes["n1"].type == RuleNodeType.ICD_DIAGNOSIS


class TestEnums:
    """测试枚举类"""

    def test_deduction_cause_values(self):
        """测试扣款原因枚举值"""
        assert DeductionCause.DRG_GROUP_ERROR.value == "drg_group_error"
        assert DeductionCause.DIAGNOSIS_MISMATCH.value == "diagnosis_mismatch"
        assert DeductionCause.DATA_INCOMPLETE.value == "data_incomplete"

    def test_appeal_type_values(self):
        """测试申诉类型枚举值"""
        assert AppealType.SUPPLEMENT_MATERIAL.value == "supplement_material"
        assert AppealType.RECLASSIFICATION.value == "reclassification"

    def test_rule_node_type_values(self):
        """测试规则节点类型枚举值"""
        assert RuleNodeType.ICD_DIAGNOSIS.value == "icd_diagnosis"
        assert RuleNodeType.SURGERY_OPERATION.value == "surgery_operation"
        assert RuleNodeType.DRG_GROUP.value == "drg_group"

    def test_relation_type_values(self):
        """测试关系类型枚举值"""
        assert RelationType.REQUIRES.value == "requires"
        assert RelationType.MUTEX.value == "mutex"
        assert RelationType.TRIGGER.value == "trigger"
        assert RelationType.CAUSES.value == "causes"