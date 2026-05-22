"""
医保规则知识图谱构建器
将规则列表构建为有向图结构，支持图验证
"""
from typing import List, Dict, Any, Set, Optional
from src.rules.models import RuleNode, RuleEdge, RuleGraph, RuleNodeType, RelationType


class RuleGraphBuilder:
    """规则图构建器"""

    def __init__(self):
        self.nodes: Dict[str, RuleNode] = {}
        self.edges: List[RuleEdge] = []

    def add_node(self, node: RuleNode) -> None:
        """添加节点到图中"""
        if node.id in self.nodes:
            raise ValueError(f"节点ID已存在: {node.id}")
        self.nodes[node.id] = node

    def add_nodes(self, nodes: List[RuleNode]) -> None:
        """批量添加节点"""
        for node in nodes:
            self.add_node(node)

    def add_edge(self, edge: RuleEdge) -> None:
        """添加边到图中"""
        if edge.source_id not in self.nodes:
            raise ValueError(f"源节点不存在: {edge.source_id}")
        if edge.target_id not in self.nodes:
            raise ValueError(f"目标节点不存在: {edge.target_id}")
        self.edges.append(edge)

    def add_edges(self, edges: List[RuleEdge]) -> None:
        """批量添加边"""
        for edge in edges:
            self.add_edge(edge)

    def build(self) -> RuleGraph:
        """构建规则图"""
        graph = RuleGraph(nodes=self.nodes, edges=self.edges)
        return graph

    def detect_cycles(self) -> List[List[str]]:
        """
        检测图中的循环依赖
        使用深度优先搜索检测环路
        返回环路节点ID列表的列表
        """
        def dfs(node_id: str, visited: Set[str], rec_stack: Set[str], path: List[str]) -> Optional[List[str]]:
            visited.add(node_id)
            rec_stack.add(node_id)
            path.append(node_id)

            for edge in self.edges:
                if edge.source_id != node_id:
                    continue

                target_id = edge.target_id
                if target_id not in visited:
                    cycle = dfs(target_id, visited, rec_stack, path)
                    if cycle:
                        return cycle
                elif target_id in rec_stack:
                    # 找到环路
                    cycle_start = path.index(target_id)
                    return path[cycle_start:] + [target_id]

            path.pop()
            rec_stack.remove(node_id)
            return None

        cycles = []
        visited: Set[str] = set()
        path: List[str] = []

        for node_id in self.nodes:
            if node_id not in visited:
                cycle = dfs(node_id, visited, set(), path)
                if cycle:
                    cycles.append(cycle)

        return cycles

    def find_isolated_nodes(self) -> List[str]:
        """查找孤立节点（没有任何边连接的节点）"""
        connected_nodes: Set[str] = set()

        for edge in self.edges:
            connected_nodes.add(edge.source_id)
            connected_nodes.add(edge.target_id)

        isolated = [node_id for node_id in self.nodes if node_id not in connected_nodes]
        return isolated

    def validate(self) -> Dict[str, List[str]]:
        """
        验证图的完整性和一致性
        返回错误字典，包含 'cycles' 和 'isolated' 键
        """
        errors: Dict[str, List[str]] = {
            "cycles": [],
            "isolated": [],
            "self_loops": []
        }

        # 检测自环
        for edge in self.edges:
            if edge.source_id == edge.target_id:
                errors["self_loops"].append(edge.source_id)

        # 检测循环依赖
        cycles = self.detect_cycles()
        errors["cycles"] = [", ".join(c) for c in cycles]

        # 查找孤立节点
        isolated = self.find_isolated_nodes()
        errors["isolated"] = isolated

        return errors

    def get_dependencies(self, node_id: str) -> List[str]:
        """获取节点的直接依赖节点ID列表"""
        dependencies = []
        for edge in self.edges:
            if edge.source_id == node_id and edge.relation_type == RelationType.REQUIRES:
                dependencies.append(edge.target_id)
        return dependencies

    def get_dependents(self, node_id: str) -> List[str]:
        """获取依赖此节点的所有节点ID列表"""
        dependents = []
        for edge in self.edges:
            if edge.target_id == node_id and edge.relation_type == RelationType.REQUIRES:
                dependents.append(edge.source_id)
        return dependents

    def get_mutex_nodes(self, node_id: str) -> List[str]:
        """获取与节点互斥的所有节点ID列表"""
        mutex_nodes = []
        for edge in self.edges:
            if edge.source_id == node_id and edge.relation_type == RelationType.MUTEX:
                mutex_nodes.append(edge.target_id)
            elif edge.target_id == node_id and edge.relation_type == RelationType.MUTEX:
                mutex_nodes.append(edge.source_id)
        return mutex_nodes

    def topological_sort(self) -> List[str]:
        """
        对图进行拓扑排序
        返回节点ID的有序列表
        """
        in_degree: Dict[str, int] = {node_id: 0 for node_id in self.nodes}
        adjacency: Dict[str, List[str]] = {node_id: [] for node_id in self.nodes}

        for edge in self.edges:
            adjacency[edge.source_id].append(edge.target_id)
            in_degree[edge.target_id] += 1

        queue = [node_id for node_id, degree in in_degree.items() if degree == 0]
        sorted_nodes = []

        while queue:
            node_id = queue.pop(0)
            sorted_nodes.append(node_id)

            for neighbor in adjacency[node_id]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(sorted_nodes) != len(self.nodes):
            raise ValueError("图中存在环路，无法完成拓扑排序")

        return sorted_nodes