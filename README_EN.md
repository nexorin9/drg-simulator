# DRG Diagnosis Selection Real-Time Grouping Simulator

Helping clinical doctors simulate DRG grouping results and medical insurance income differences for different primary and secondary diagnosis combinations in real-time when filling in diagnoses.

## Project Overview

Based on CN-DRG/CHS-DRG rules, supports diagnosis combination comparison, outputting grouping results, weights, and estimated income. This tool is designed to assist clinical doctors in quickly understanding the impact of different diagnosis combinations on DRG grouping during daily diagnosis entry, enabling more reasonable diagnosis selection.

## Features

- **Real-time Grouping Simulation**: Enter primary diagnosis, secondary diagnoses, and procedures to get DRG grouping results instantly
- **Multi-combination Comparison**: Supports comparing income differences across multiple diagnosis combinations simultaneously
- **Diagnosis Search**: Supports fuzzy search by ICD-10 diagnosis codes and names
- **Procedure Matching**: Supports fuzzy search by ICD-9-CM-3 procedure codes and names
- **CC/MCC Judgment**: Automatically determines if secondary diagnoses are significant complications or major complications
- **Weight & Rate Calculation**: Calculates estimated medical insurance income based on grouping results

## Technical Architecture

- **Backend**: Python + FastAPI
- **CLI Tool**: Typer + Rich
- **Data**: JSON-format DRG rule data
- **Frontend**: Vanilla HTML/CSS/JavaScript

## Installation

```bash
# Clone the project
cd drg-simulator

# Install dependencies
pip install -r requirements.txt
```

## Usage

### CLI Tool

```bash
# View help
python -m src.cli --help

# Simulate grouping (primary diagnosis + secondary diagnoses + procedure)
python -m src.cli simulate --main I21.0 -s I10,I25.1 -p 36.06

# List MDCs
python -m src.cli list-mdcs

# List ADRGs under a specific MDC
python -m src.cli list-adrgs --mdc 01

# List DRGs under a specific ADRG
python -m src.cli list-drgs --adrg ES31

# Search diagnoses (supports ICD-10 code or name fuzzy search)
python -m src.cli search --query 急性心梗
python -m src.cli search --query I21

# Search procedures (supports ICD-9-CM-3 code or name fuzzy search)
python -m src.cli search --type procedure --query 支架
python -m src.cli search -t procedure -q 36.06

# Compare multiple diagnosis combinations (use | to separate combinations)
# Format: primary_diagnosis[,secondary_diagnosis...][;procedure...]
python -m src.cli compare -c "I21.0;I10|I21.0;I10,E11.9"

# Compare with procedures
python -m src.cli compare -c "I21.0;I10;36.06|I21.0;I10;36.07"

# JSON output (for program processing)
python -m src.cli simulate --main I21.0 --json
python -m src.cli list-mdcs --json
```

### Web Interface

```bash
# Start the service
uvicorn src.web:app --reload --port 8000

# Visit http://localhost:8000
```

Web interface supports:
- Diagnosis search and selection (ICD-10 code/name fuzzy search)
- Secondary diagnosis multi-select (add/remove)
- Procedure multi-select
- Real-time grouping simulation
- Multi-combination comparison mode

### API

```bash
# Single grouping simulation
curl -X POST http://localhost:8000/api/v1/simulate \
  -H "Content-Type: application/json" \
  -d '{
    "main_diagnosis": {"code": "I21.0", "name": "急性心肌梗塞"},
    "secondary_diagnoses": [
      {"code": "I10", "name": "高血压"},
      {"code": "I25.1", "name": "动脉粥样硬化性心脏病"}
    ],
    "procedures": [
      {"code": "36.06", "name": "冠脉支架植入"}
    ]
  }'

# Multi-combination comparison
curl -X POST http://localhost:8000/api/v1/compare \
  -H "Content-Type: application/json" \
  -d '{
    "combinations": [
      {
        "id": " combo1",
        "main_diagnosis": {"code": "I21.0", "name": "急性心肌梗塞"},
        "secondary_diagnoses": [{"code": "I10", "name": "高血压"}],
        "procedures": []
      },
      {
        "id": "combo2",
        "main_diagnosis": {"code": "I21.0", "name": "急性心肌梗塞"},
        "secondary_diagnoses": [
          {"code": "I10", "name": "高血压"},
          {"code": "E11.9", "name": "2型糖尿病"}
        ],
        "procedures": []
      }
    ]
  }'

# List MDCs
curl http://localhost:8000/api/v1/mdcs

# List ADRGs under a specific MDC
curl http://localhost:8000/api/v1/adrgs/MDC01

# List DRGs under a specific ADRG
curl http://localhost:8000/api/v1/drgs/ES31

# Diagnosis fuzzy search
curl "http://localhost:8000/api/v1/diagnoses/search?q=心梗"

# Procedure fuzzy search
curl "http://localhost:8000/api/v1/procedures/search?q=支架"
```

## FAQ

**Q: The grouping result doesn't match the actual medical insurance settlement result?**
A: This tool uses simplified DRG rule data for demonstration and auxiliary understanding of DRG grouping logic. Actual DRG grouping rules should be based on the latest policies published by the local medical insurance department. Grouping results are for reference only.

**Q: How to determine the primary diagnosis code?**
A: The primary diagnosis should be the disease that has the greatest impact on this hospitalization cost and requires the main treatment. According to medical insurance regulations, the primary diagnosis is generally the disease or condition that caused the patient's main reason for hospitalization.

**Q: What's the difference between CC and MCC?**
A: CC (Complication or Comorbidity) is a complication or comorbidity, while MCC (Major CC) is a major complication or comorbidity. MCC has a greater impact on DRG grouping weight and may lead to entering a higher-cost DRG group.

**Q: Why did the estimated income decrease after adding a secondary diagnosis?**
A: Some secondary diagnosis combinations may lead to entering a different but lower-weight DRG group, or trigger MCC rules causing regrouping. It is recommended to use the comparison function to analyze specific differences.

**Q: Which regions' DRG rules are supported?**
A: The current version is designed based on CN-DRG/CHS-DRG general rules, supporting rule adaptation for DRG payment reforms in various provinces and cities. Actual rules may vary by region and require updating the rule data in the data/ directory.

**Q: CLI tool won't start, showing module not found?**
A: Ensure you are executing from the project root directory and have installed dependencies from requirements.txt. Try: `pip install -r requirements.txt`

**Q: Can't access the web interface?**
A: Check if the uvicorn service is started: `uvicorn src.web:app --reload --port 8000`. Confirm that port 8000 is not occupied by other programs.

## Data Description

This project contains simplified DRG rule data for demonstration and auxiliary understanding of DRG grouping logic. Actual DRG grouping rules are subject to the local medical insurance department's published standards.

### MDC (Major Diagnostic Category)

- MDC 01: Nervous System Diseases
- MDC 05: Circulatory System Diseases
- MDC 06: Digestive System Diseases
- MDC 08: Musculoskeletal System Diseases
- MDC 14: Pregnancy & Childbirth

### Terminology

- **MDC**: Major Diagnostic Category
- **ADRG**: Adjacent DRG
- **DRG**: Diagnosis Related Group
- **CC**: Complication or Comorbidity
- **MCC**: Major CC

## Directory Structure

```
drg-simulator/
├── README.md
├── requirements.txt
├── .gitignore
├── buymeacoffee.png
├── src/
│   ├── __init__.py
│   ├── engine.py        # Core grouping engine
│   ├── rules_loader.py  # Rule data loader
│   ├── diagnosis_matcher.py   # Diagnosis matching
│   ├── procedure_matcher.py   # Procedure matching
│   ├── cc_mcc_judge.py  # CC/MCC judgment
│   ├── result_formatter.py    # Result formatter
│   ├── comparator.py    # Comparison analysis
│   ├── cli.py           # CLI tool
│   └── web.py           # Web service
├── data/
│   ├── mdc_schema.json
│   ├── adrg_schema.json
│   ├── drg_schema.json
│   └── procedure_mapping.json
├── static/
│   ├── index.html
│   ├── style.css
│   └── app.js
└── tests/
    ├── test_rules_loader.py
    ├── test_diagnosis_matcher.py
    ├── test_procedure_matcher.py
    ├── test_cc_mcc_judge.py
    ├── test_engine.py
    ├── test_result_formatter.py
    └── test_comparator.py
```

## Disclaimer

This tool is for auxiliary reference only and cannot replace professional medical judgment. Actual DRG grouping results are subject to the final review by the local medical insurance agency. Any consequential decisions made using this tool are the sole responsibility of the user.
