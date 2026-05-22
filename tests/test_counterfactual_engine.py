"""反事实推理引擎测试"""
import pytest
from src.engine.counterfactual_engine import CounterfactualEngine, SupplementField, SupplementPath
from src.engine.deduction_record import DeductionRecord
from src.rules.models import RuleGraph, RuleNode, RuleNodeType, RuleEdge, RelationType


def create_sample_rule_graph() -> RuleGraph:
    """创建示例规则图"""
    graph = RuleGraph()

    # 添加 DRG 分组节点
    drg_node = RuleNode(
        id="drg_1",
        type=RuleNodeType.DRG_GROUP,
        description="DRG分组：阑尾切除术",
        conditions={"codes": ["B36"]}
    )

    # 添加诊断节点
    diag_node = RuleNode(
        id="diag_1",
        type=RuleNodeType.ICD_DIAGNOSIS,
        description="急性阑尾炎诊断",
        conditions={"codes": ["A01.0", "K35.0"]}
    )

    # 添加手术节点
    surgery_node = RuleNode(
        id="surgery_1",
        type=RuleNodeType.SURGERY_OPERATION,
        description="阑尾切除术",
        conditions={"codes": ["47.01", "47.09"]}
    )

    # 添加年龄条件节点
    age_node = RuleNode(
        id="age_1",
        type=RuleNodeType.AGE_CONDITION,
        description="患者年龄：18-70岁",
        conditions={"age_range": "18-70"}
    )

    # 添加互斥节点
    complexity_node = RuleNode(
        id="complexity_1",
        type=RuleNodeType.CUSTOM,
        description="复杂合并症",
        conditions={"excluded_codes": ["K35.8"]}
    )

    # 添加节点到图
    graph.add_node(drg_node)
    graph.add_node(diag_node)
    graph.add_node(surgery_node)
    graph.add_node(age_node)
    graph.add_node(complexity_node)

    # 添加边
    graph.add_edge(RuleEdge(
        source_id="diag_1",
        target_id="drg_1",
        relation_type=RelationType.REQUIRES
    ))

    graph.add_edge(RuleEdge(
        source_id="surgery_1",
        target_id="drg_1",
        relation_type=RelationType.REQUIRES
    ))

    graph.add_edge(RuleEdge(
        source_id="age_1",
        target_id="drg_1",
        relation_type=RelationType.REQUIRES
    ))

    graph.add_edge(RuleEdge(
        source_id="complexity_1",
        target_id="drg_1",
        relation_type=RelationType.MUTEX
    ))

    return graph


def create_sample_deduction_record() -> DeductionRecord:
    """创建示例扣款记录"""
    return DeductionRecord(
        patient_id="P001",
        visit_id="V001",
        deduction_id="D001",
        drg_code="B36",
        surgery_codes=["47.01"],
        diagnosis_codes=["K35.0"],
        deduction_amount=1500.0,
        deduction_reason="DRG分组错误：缺少年龄验证",
        hospital_dept="外科"
    )


class TestCounterfactualEngine:
    """反事实推理引擎测试"""

    def test_enumerate_minimal_paths_basic(self):
        """基本路径枚举测试"""
        engine = CounterfactualEngine()
        record = create_sample_deduction_record()
        graph = create_sample_rule_graph()

        paths = engine.enumerate_minimal_paths(record, graph)

        assert isinstance(paths, list)
        # 可能找到一些路径（取决于具体规则匹配逻辑）
        for path in paths:
            assert isinstance(path, SupplementPath)
            assert path.path_id
            assert len(path.supplement_fields) >= 0
            assert 0 <= path.priority_score <= 100
            assert 0 <= path.estimated_success_rate <= 1

    def test_enumerate_minimal_paths_no_match(self):
        """无匹配时的处理"""
        engine = CounterfactualEngine()
        record = DeductionRecord(
            patient_id="P002",
            visit_id="V002",
            deduction_id="D002",
            drg_code="UNKNOWN",
            surgery_codes=[],
            diagnosis_codes=[],
            deduction_amount=500.0,
            deduction_reason="未知原因",
            hospital_dept="内科"
        )
        graph = create_sample_rule_graph()

        paths = engine.enumerate_minimal_paths(record, graph)

        # 即使没有精确匹配，也应该返回结果（可能为空列表或使用推断）
        assert isinstance(paths, list)

    def test_find_relevant_nodes_by_drg(self):
        """按DRG编码查找相关节点"""
        engine = CounterfactualEngine()
        record = create_sample_deduction_record()
        graph = create_sample_rule_graph()

        relevant = engine._find_relevant_nodes(record, graph)

        assert isinstance(relevant, list)
        # 应该找到drg_1节点
        assert "drg_1" in relevant

    def test_find_relevant_nodes_by_diagnosis(self):
        """按诊断编码查找相关节点"""
        engine = CounterfactualEngine()
        record = create_sample_deduction_record()
        graph = create_sample_rule_graph()

        relevant = engine._find_relevant_nodes(record, graph)

        # 应该找到diag_1节点
        assert "diag_1" in relevant

    def test_infer_relevant_nodes(self):
        """推断相关节点"""
        engine = CounterfactualEngine()
        record = DeductionRecord(
            patient_id="P003",
            visit_id="V003",
            deduction_id="D003",
            drg_code="",
            surgery_codes=[],
            diagnosis_codes=[],
            deduction_amount=800.0,
            deduction_reason="手术编码缺失",
            hospital_dept="外科"
        )
        graph = create_sample_rule_graph()

        relevant = engine._infer_relevant_nodes(record, graph)

        assert isinstance(relevant, list)

    def test_check_node_satisfied(self):
        """节点满足性检查"""
        engine = CounterfactualEngine()
        record = create_sample_deduction_record()
        graph = create_sample_rule_graph()

        # 检查诊断节点
        diag_node = graph.get_node("diag_1")
        assert engine._check_node_satisfied(diag_node, record) == True

        # 检查手术节点
        surgery_node = graph.get_node("surgery_1")
        assert engine._check_node_satisfied(surgery_node, record) == True

        # 检查年龄节点（记录中没有年龄信息）
        age_node = graph.get_node("age_1")
        assert engine._check_node_satisfied(age_node, record) == False

    def test_generate_supplement_field(self):
        """生成补充字段"""
        engine = CounterfactualEngine()
        record = create_sample_deduction_record()
        graph = create_sample_rule_graph()

        diag_node = graph.get_node("diag_1")
        supplement = engine._generate_supplement_field(diag_node, record)

        assert isinstance(supplement, SupplementField)
        assert supplement.field_name == "diagnosis_codes"
        assert supplement.field_type == "icd_code"

    def test_calculate_priority_score(self):
        """优先级评分计算"""
        engine = CounterfactualEngine()

        # 补充字段少、扣款金额高 -> 高优先级
        score1 = engine._calculate_priority_score(1, 5000.0)
        score2 = engine._calculate_priority_score(3, 5000.0)

        assert score1 > score2  # 补充字段少的分数更高

        # 补充字段相同、扣款金额不同
        score3 = engine._calculate_priority_score(2, 1000.0)
        score4 = engine._calculate_priority_score(2, 5000.0)

        assert score3 > score4  # 扣款金额低的分数更高

    def test_estimate_success_rate(self):
        """成功率估算"""
        engine = CounterfactualEngine()
        graph = create_sample_rule_graph()

        # 单个补充字段 -> 高成功率
        fields1 = [
            SupplementField("f1", "icd_code", "", "", "")
        ]
        rate1 = engine._estimate_success_rate(fields1, graph)
        assert rate1 > 0.5

        # 多个补充字段 -> 较低成功率
        fields2 = [
            SupplementField("f1", "icd_code", "", "", ""),
            SupplementField("f2", "surgery_code", "", "", ""),
            SupplementField("f3", "description", "", "", "")
        ]
        rate2 = engine._estimate_success_rate(fields2, graph)
        assert rate2 < rate1

    def test_analyze_and_explain(self):
        """综合分析"""
        engine = CounterfactualEngine()
        record = create_sample_deduction_record()
        graph = create_sample_rule_graph()

        result = engine.analyze_and_explain(record, graph)

        assert isinstance(result, dict)
        assert "deduction_record_id" in result
        assert "paths" in result
        assert "summary" in result
        assert result["deduction_record_id"] == "D001"

    def test_path_to_dict(self):
        """路径转字典"""
        engine = CounterfactualEngine()

        path = SupplementPath(
            path_id="test_path",
            path_nodes=["node1", "node2"],
            supplement_fields=[
                SupplementField(
                    field_name="diagnosis_codes",
                    field_type="icd_code",
                    current_value=["K35.0"],
                    suggested_value=["K35.0", "K35.1"],
                    reason="需要补充诊断"
                )
            ],
            priority_score=85.0,
            estimated_success_rate=0.75
        )

        path_dict = engine._path_to_dict(path)

        assert path_dict["path_id"] == "test_path"
        assert path_dict["path_nodes"] == ["node1", "node2"]
        assert len(path_dict["supplement_fields"]) == 1
        assert path_dict["priority_score"] == 85.0
        assert path_dict["estimated_success_rate"] == 0.75

    def test_max_depth_limit(self):
        """最大深度限制"""
        engine = CounterfactualEngine(max_depth=2, max_paths=5, max_supplements=2)

        assert engine.max_depth == 2
        assert engine.max_paths == 5
        assert engine.max_supplements == 2

    def test_empty_deduction_record(self):
        """空扣款记录"""
        engine = CounterfactualEngine()
        record = DeductionRecord(
            patient_id="",
            visit_id="",
            deduction_id="D_EMPTY",
            drg_code="",
            surgery_codes=[],
            diagnosis_codes=[],
            deduction_amount=0.0,
            deduction_reason="",
            hospital_dept=""
        )
        graph = create_sample_rule_graph()

        # 不应抛出异常
        paths = engine.enumerate_minimal_paths(record, graph)
        assert isinstance(paths, list)

    def test_generate_summary(self):
        """摘要生成"""
        engine = CounterfactualEngine()
        record = create_sample_deduction_record()
        graph = create_sample_rule_graph()

        paths = engine.enumerate_minimal_paths(record, graph)
        summary = engine._generate_summary(record, paths)

        assert isinstance(summary, str)
        assert "D001" in summary or len(summary) > 0