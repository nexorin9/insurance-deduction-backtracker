# Insurance Deduction Backtracker - Appeal Assistance System

## Project Overview

The Insurance Deduction Backtracker system models medical insurance audit rules as a knowledge graph. Given deduction records, the engine enumerates the minimal supplementation path and outputs a "supplementary materials checklist + appeal priority ranking," enabling handlers to prepare appeals in one step.

## Core Features

- **Rule Parsing Engine**: Parses medical insurance audit rules (ICD codes, surgical procedures, drug indications, etc.)
- **Causal Graph Builder**: Constructs rules into a directed graph structure, supporting dependency/exclusion relationships
- **Counterfactual Reasoning Engine**: Enumerates minimal necessary field combinations, sorted by supplementation volume
- **Appeal Priority Ranker**: Calculates priority based on deduction amount, success rate estimate, and number of supplementary fields
- **LLM Appeal Draft Generator**: Calls Claude/OpenAI to generate natural language appeal materials (optional module)
- **TypeScript/Node.js CLI**: Cross-platform command-line tool with color output
- **Web Visualization Dashboard**: Displays appeal priority and supplementary field details

## Tech Stack

- **Python**: Rule engine, graph construction, counterfactual reasoning
- **TypeScript/Node.js**: CLI tool, Web API service
- **Knowledge Graph**: NetworkX
- **Data Processing**: Pandas

## Quick Start

### Install Dependencies

```bash
# Python dependencies
pip install -r requirements.txt

# Node.js dependencies
cd cli-package && npm install
```

### CLI Usage

```bash
# Analyze deduction records
python src/cli/main.py --input data/deduction_records_sample.csv --rules data/insurance_rules_sample.yaml --output output/

# Enable LLM appeal draft
python src/cli/main.py --input data/deduction_records_sample.csv --llm --output output/
```

### API Service

```bash
cd src/api && npx ts-node server.ts
```

## Project Structure

```
insurance-deduction-backtracker/
├── data/                    # Sample data
│   ├── insurance_rules_sample.yaml
│   └── deduction_records_sample.csv
├── templates/               # Report templates
│   └── appeal_report.html.j2
├── src/
│   ├── rules/              # Rule parsing
│   ├── graph/              # Graph construction
│   ├── engine/             # Core engine
│   ├── cli/                # Python CLI
│   └── api/                # Web API
├── cli-package/             # Node.js CLI project
└── README.md
```

## Project Background

This project addresses the pain points faced by medical insurance handlers when processing deduction appeals:

1. **Complex Rules**: Medical insurance audit rules are numerous and interconnected, making manual梳理 difficult
2. **Difficult Localization**: Deduction reasons are unclear, making it hard to determine the minimal supplementary fields
3. **Low Efficiency**: Manually preparing appeal materials is time-consuming and prone to omissions

Through knowledge graphs and counterfactual reasoning, it helps handlers quickly locate issues, prepare materials, and improve appeal efficiency.

## Use Cases

- Daily deduction processing for medical insurance departments
- Hospital medical insurance office reconciliation and appeal preparation
- Grade评审 materials preparation
- Flight inspection self-inspection

---

## Support the Author

If you find this project helpful, your support is welcome!
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Currency | Address |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |