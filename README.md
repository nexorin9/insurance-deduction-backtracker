# 医保扣款逆向追因申诉辅助系统

## 项目简介

医保扣款逆向追因申诉辅助系统（Insurance Deduction Backtracker）将医保审核规则建模为知识图谱，输入扣款明细，引擎枚举最小补充路径，输出「补充材料清单 + 申诉优先级排序」，让经办人一步到位准备申诉。

## 核心功能

- **规则解析引擎**：解析医保审核规则（ICD编码、手术操作、药品适应证等）
- **因果图谱构建器**：将规则构建为有向图结构，支持依赖/互斥关系
- **反事实推理引擎**：枚举最小必要补充字段组合，按补充量排序
- **申诉优先级排序器**：基于扣款金额、成功率预估、补充字段数量计算优先级
- **LLM申诉草稿生成器**：调用 Claude/OpenAI 生成自然语言申诉材料（可选模块）
- **TypeScript/Node.js CLI**：跨语言命令行工具，支持彩色输出
- **Web 可视化看板**：展示申诉优先级和补充字段详情

## 技术栈

- **Python**：规则引擎、图谱构建、反事实推理
- **TypeScript/Node.js**：CLI 工具、Web API 服务
- **知识图谱**：NetworkX
- **数据处理**：Pandas

## 快速开始

### 安装依赖

```bash
# Python 依赖
pip install -r requirements.txt

# Node.js 依赖
cd cli-package && npm install
```

### CLI 使用

```bash
# 分析扣款记录
python src/cli/main.py --input data/deduction_records_sample.csv --rules data/insurance_rules_sample.yaml --output output/

# 启用 LLM 申诉草稿
python src/cli/main.py --input data/deduction_records_sample.csv --llm --output output/
```

### API 服务

```bash
cd src/api && npx ts-node server.ts
```

## 目录结构

```
insurance-deduction-backtracker/
├── data/                    # 示例数据
│   ├── insurance_rules_sample.yaml
│   └── deduction_records_sample.csv
├── templates/               # 报告模板
│   └── appeal_report.html.j2
├── src/
│   ├── rules/              # 规则解析
│   ├── graph/              # 图谱构建
│   ├── engine/             # 核心引擎
│   ├── cli/                # Python CLI
│   └── api/               # Web API
├── cli-package/            # Node.js CLI 项目
└── README.md
```

## 项目背景

本项目针对医保经办人员在处理扣款申诉时面临的痛点：

1. **规则复杂**：医保审核规则多且相互关联，人工梳理困难
2. **定位困难**：扣款原因不明确，难以确定最小补充字段
3. **效率低下**：手工准备申诉材料耗时且容易遗漏

通过知识图谱和反事实推理，帮助经办人快速定位问题、准备材料、提升申诉效率。

## 适用场景

- 医保经办部门日常扣款处理
- 医院医保办对账与申诉准备
- 等级评审材料准备
- 飞行检查自查

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |