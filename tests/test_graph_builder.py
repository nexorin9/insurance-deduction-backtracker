"""
规则图构建器单元测试
"""
import pytest
from src.rules.models import RuleNode, RuleEdge, RuleNodeType, RelationType
from src.rules.graph_builder import RuleGraphBuilder


class TestRuleGraphBuilder:
    """规则图构建器测试类"""

    def test_add_node(self):
        """测试添加节点"""
        builder = RuleGraphBuilder()
        node = RuleNode(
            id="test_node",
            type=RuleNodeType.ICD_DIAGNOSIS,
            description="测试节点"
        )
        builder.add_node(node)
        assert "test_node" in builder.nodes

    def test_add_duplicate_node_raises(self):
        """测试添加重复节点会抛出异常"""
        builder = RuleGraphBuilder()
        node = RuleNode(
            id="test_node",
            type=RuleNodeType.ICD_DIAGNOSIS,
            description="测试节点"
        )
        builder.add_node(node)
        with pytest.raises(ValueError, match="节点ID已存在"):
            builder.add_node(node)

    def test_add_edge(self):
        """测试添加边"""
        builder = RuleGraphBuilder()
        node1 = RuleNode(id="node1", type=RuleNodeType.ICD_DIAGNOSIS, description="节点1")
        node2 = RuleNode(id="node2", type=RuleNodeType.SURGERY_OPERATION, description="节点2")
        builder.add_node(node1)
        builder.add_node(node2)

        edge = RuleEdge(
            source_id="node1",
            target_id="node2",
            relation_type=RelationType.REQUIRES
        )
        builder.add_edge(edge)
        assert len(builder.edges) == 1

    def test_add_edge_nonexistent_node_raises(self):
        """测试添加边到不存在的节点会抛出异常"""
        builder = RuleGraphBuilder()
        node = RuleNode(id="node1", type=RuleNodeType.ICD_DIAGNOSIS, description="节点1")
        builder.add_node(node)

        edge = RuleEdge(
            source_id="node1",
            target_id="nonexistent",
            relation_type=RelationType.REQUIRES
        )
        with pytest.raises(ValueError, match="目标节点不存在"):
            builder.add_edge(edge)

    def test_build(self):
        """测试构建规则图"""
        builder = RuleGraphBuilder()
        node1 = RuleNode(id="node1", type=RuleNodeType.ICD_DIAGNOSIS, description="节点1")
        node2 = RuleNode(id="node2", type=RuleNodeType.SURGERY_OPERATION, description="节点2")
        builder.add_node(node1)
        builder.add_node(node2)

        edge = RuleEdge(
            source_id="node1",
            target_id="node2",
            relation_type=RelationType.REQUIRES
        )
        builder.add_edge(edge)

        graph = builder.build()
        assert len(graph.nodes) == 2
        assert len(graph.edges) == 1
        assert "node1" in graph.nodes
        assert "node2" in graph.nodes

    def test_detect_cycles_no_cycle(self):
        """测试无环路时返回空"""
        builder = RuleGraphBuilder()
        node1 = RuleNode(id="node1", type=RuleNodeType.ICD_DIAGNOSIS, description="节点1")
        node2 = RuleNode(id="node2", type=RuleNodeType.SURGERY_OPERATION, description="节点2")
        builder.add_node(node1)
        builder.add_node(node2)

        edge = RuleEdge(
            source_id="node1",
            target_id="node2",
            relation_type=RelationType.REQUIRES
        )
        builder.add_edge(edge)

        cycles = builder.detect_cycles()
        assert len(cycles) == 0

    def test_detect_cycles_with_cycle(self):
        """测试检测环路"""
        builder = RuleGraphBuilder()
        node1 = RuleNode(id="node1", type=RuleNodeType.ICD_DIAGNOSIS, description="节点1")
        node2 = RuleNode(id="node2", type=RuleNodeType.SURGERY_OPERATION, description="节点2")
        node3 = RuleNode(id="node3", type=RuleNodeType.DRG_GROUP, description="节点3")
        builder.add_node(node1)
        builder.add_node(node2)
        builder.add_node(node3)

        # node1 -> node2 -> node3 -> node1
        builder.add_edge(RuleEdge(source_id="node1", target_id="node2", relation_type=RelationType.REQUIRES))
        builder.add_edge(RuleEdge(source_id="node2", target_id="node3", relation_type=RelationType.REQUIRES))
        builder.add_edge(RuleEdge(source_id="node3", target_id="node1", relation_type=RelationType.REQUIRES))

        cycles = builder.detect_cycles()
        assert len(cycles) > 0

    def test_find_isolated_nodes(self):
        """测试查找孤立节点"""
        builder = RuleGraphBuilder()
        node1 = RuleNode(id="node1", type=RuleNodeType.ICD_DIAGNOSIS, description="节点1")
        node2 = RuleNode(id="node2", type=RuleNodeType.SURGERY_OPERATION, description="节点2")
        node3 = RuleNode(id="node3", type=RuleNodeType.DRG_GROUP, description="节点3")
        builder.add_node(node1)
        builder.add_node(node2)
        builder.add_node(node3)

        # node1 和 node2 有边连接，node3 孤立
        builder.add_edge(RuleEdge(source_id="node1", target_id="node2", relation_type=RelationType.REQUIRES))

        isolated = builder.find_isolated_nodes()
        assert "node3" in isolated

    def test_validate_no_errors(self):
        """测试验证无错误"""
        builder = RuleGraphBuilder()
        node1 = RuleNode(id="node1", type=RuleNodeType.ICD_DIAGNOSIS, description="节点1")
        node2 = RuleNode(id="node2", type=RuleNodeType.SURGERY_OPERATION, description="节点2")
        builder.add_node(node1)
        builder.add_node(node2)

        builder.add_edge(RuleEdge(source_id="node1", target_id="node2", relation_type=RelationType.REQUIRES))

        errors = builder.validate()
        assert len(errors["cycles"]) == 0
        assert len(errors["isolated"]) == 0
        assert len(errors["self_loops"]) == 0

    def test_add_edge_self_loop_raises(self):
        """测试添加自环边会抛出异常（模型层已校验）"""
        builder = RuleGraphBuilder()
        node1 = RuleNode(id="node1", type=RuleNodeType.ICD_DIAGNOSIS, description="节点1")
        builder.add_node(node1)

        # RuleEdge.__post_init__ 在构造时即拒绝自环
        with pytest.raises(ValueError, match="源节点和目标节点不能相同"):
            RuleEdge(source_id="node1", target_id="node1", relation_type=RelationType.REQUIRES)

    def test_validate_self_loop(self):
        """测试检测自环（由于模型层已拦截，此场景不实际发生）"""
        builder = RuleGraphBuilder()
        node1 = RuleNode(id="node1", type=RuleNodeType.ICD_DIAGNOSIS, description="节点1")
        builder.add_node(node1)

        # 自环在构造时被拦截，validate 不应报告自环
        errors = builder.validate()
        assert "node1" not in errors["self_loops"]

    def test_get_dependencies(self):
        """测试获取节点依赖"""
        builder = RuleGraphBuilder()
        node1 = RuleNode(id="node1", type=RuleNodeType.ICD_DIAGNOSIS, description="节点1")
        node2 = RuleNode(id="node2", type=RuleNodeType.SURGERY_OPERATION, description="节点2")
        builder.add_node(node1)
        builder.add_node(node2)

        builder.add_edge(RuleEdge(source_id="node1", target_id="node2", relation_type=RelationType.REQUIRES))

        deps = builder.get_dependencies("node1")
        assert "node2" in deps

    def test_get_mutex_nodes(self):
        """测试获取互斥节点"""
        builder = RuleGraphBuilder()
        node1 = RuleNode(id="node1", type=RuleNodeType.ICD_DIAGNOSIS, description="节点1")
        node2 = RuleNode(id="node2", type=RuleNodeType.SURGERY_OPERATION, description="节点2")
        builder.add_node(node1)
        builder.add_node(node2)

        builder.add_edge(RuleEdge(source_id="node1", target_id="node2", relation_type=RelationType.MUTEX))

        mutex = builder.get_mutex_nodes("node1")
        assert "node2" in mutex

    def test_topological_sort(self):
        """测试拓扑排序"""
        builder = RuleGraphBuilder()
        node1 = RuleNode(id="node1", type=RuleNodeType.ICD_DIAGNOSIS, description="节点1")
        node2 = RuleNode(id="node2", type=RuleNodeType.SURGERY_OPERATION, description="节点2")
        builder.add_node(node1)
        builder.add_node(node2)

        builder.add_edge(RuleEdge(source_id="node1", target_id="node2", relation_type=RelationType.REQUIRES))

        sorted_nodes = builder.topological_sort()
        assert sorted_nodes.index("node1") < sorted_nodes.index("node2")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])