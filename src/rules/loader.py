"""
医保规则加载器
从 YAML/JSON 文件加载医保审核规则定义
"""
import yaml
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from src.rules.models import RuleNode, RuleEdge, RuleGraph, RuleNodeType, RelationType


class RuleLoader:
    """规则加载器"""

    def __init__(self, encoding: str = "utf-8"):
        self.encoding = encoding

    def load_from_yaml(self, file_path: str) -> List[Dict[str, Any]]:
        """从 YAML 文件加载规则"""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"规则文件不存在: {file_path}")

        with open(path, "r", encoding=self.encoding) as f:
            data = yaml.safe_load(f)

        if not data:
            raise ValueError(f"规则文件为空: {file_path}")

        return data

    def load_from_json(self, file_path: str) -> List[Dict[str, Any]]:
        """从 JSON 文件加载规则"""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"规则文件不存在: {file_path}")

        with open(path, "r", encoding=self.encoding) as f:
            data = json.load(f)

        if not data:
            raise ValueError(f"规则文件为空: {file_path}")

        return data

    def load(self, file_path: str) -> List[Dict[str, Any]]:
        """自动识别格式加载规则"""
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix in [".yaml", ".yml"]:
            return self.load_from_yaml(file_path)
        elif suffix == ".json":
            return self.load_from_json(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {suffix}")

    def parse_nodes(self, raw_rules: List[Dict[str, Any]]) -> Dict[str, RuleNode]:
        """解析规则节点"""
        nodes = {}
        for rule in raw_rules:
            if "node" not in rule:
                continue

            node_data = rule["node"]
            try:
                node_type = RuleNodeType(node_data.get("type", "custom"))
            except ValueError:
                node_type = RuleNodeType.CUSTOM

            node = RuleNode(
                id=node_data["id"],
                type=node_type,
                description=node_data.get("description", ""),
                conditions=node_data.get("conditions", {}),
                exclusions=node_data.get("exclusions", []),
                metadata=node_data.get("metadata", {})
            )
            nodes[node.id] = node

        return nodes

    def parse_edges(self, raw_rules: List[Dict[str, Any]]) -> List[RuleEdge]:
        """解析规则边"""
        edges = []
        for rule in raw_rules:
            if "edge" not in rule:
                continue

            edge_data = rule["edge"]
            try:
                relation_type = RelationType(edge_data.get("relation_type", "requires"))
            except ValueError:
                relation_type = RelationType.REQUIRES

            edge = RuleEdge(
                source_id=edge_data["source_id"],
                target_id=edge_data["target_id"],
                relation_type=relation_type,
                weight=edge_data.get("weight", 1.0),
                metadata=edge_data.get("metadata", {})
            )
            edges.append(edge)

        return edges

    def load_graph(self, file_path: str) -> RuleGraph:
        """加载规则图"""
        raw_rules = self.load(file_path)
        nodes = self.parse_nodes(raw_rules)
        edges = self.parse_edges(raw_rules)

        graph = RuleGraph()
        for node in nodes.values():
            graph.add_node(node)
        for edge in edges:
            graph.add_edge(edge)

        return graph