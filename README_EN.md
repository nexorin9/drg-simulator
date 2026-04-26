# DRG Real-Time Grouping Simulator

> Embed a "What-if" DRG grouping simulation engine in the physician workstation. Input the current diagnosis + surgical procedure combination to instantly output "estimated grouping + payment amount + in-group ranking," assisting in clinical pathway optimization.

## Project Overview

This tool helps physicians see the impact of clinical decisions on DRG results without actually placing orders. By entering a patient's diagnosis and surgical procedure combinations, it simulates DRG grouping results, estimated payment amounts, and in-group rankings in real time, providing data support for clinical pathway optimization.

## Core Features

- **What-if Grouping Simulation**: Enter diagnosis + surgical combinations to get real-time DRG grouping results
- **Multi-Scenario Comparison**: Support simultaneous simulation of multiple clinical scenarios for intuitive comparison
- **Payment Estimation**: Calculate estimated patient/insurance payment amounts based on local DRG payment standards
- **In-Group Ranking Analysis**: Display distribution of cases in the same group to help understand cost reasonableness
- **CLI Interface**: Command-line tool for convenient operation
- **HTML Visualization Report**: Generate attractive simulation result cards for sharing

## Tech Stack

- **Runtime**: Node.js
- **Language**: TypeScript
- **Data Processing**: xlsx, csv-parser
- **Rule Engine**: json-logic
- **Template Engine**: EJS
- **Terminal Beautification**: chalk, ora

## Directory Structure

```
drg-simulator/
├── data/                  # Data files directory
│   ├── adrg-rules-sample.csv    # ADRG rule representation samples
│   ├── drg-payment-standards-sample.csv  # DRG payment standards samples
│   ├── test-cases.json         # Test cases
│   └── historical-cases.json  # Historical data (for backtesting)
├── templates/             # HTML templates directory
│   └── simulator-card.ejs      # Simulation result card template
├── src/                   # Source code directory
│   ├── types/             # Type definitions
│   ├── classifiers/       # MDC/prior grouping classifiers
│   ├── loaders/           # Data loaders
│   ├── engines/           # Grouping engine
│   ├── cli/               # CLI tool
│   └── generators/        # Report generator
├── .gitignore
├── .env.example
├── package.json
├── tsconfig.json
└── README.md
```

## Quick Start

### Install Dependencies

```bash
npm install
```

### Build Project

```bash
npm run build
```

### Run CLI

```bash
# Interactive mode
npm run cli

# Non-interactive mode (specify parameters)
npm run cli -- --diagnosis J18.901 --operations 31.1xxx
```

### Generate HTML Report

```bash
npm run cli -- --html --output report.html
```

## Usage Example

```
$ npm run cli

? Please enter the primary diagnosis code (e.g., J18.901): J18.901
? Please enter surgical procedure codes (e.g., 31.1xxx, multiple separated by commas): 31.1xxx
? Please select the payment standard city: Hangzhou

Simulating DRG grouping...

✓ Estimated grouping: ES31 (Respiratory system infection/inflammation, with surgical procedure)
✓ Payment amount: ¥12,450 (Hangzhou DRG standard)
✓ In-group ranking: 45th percentile (cost slightly below group average)

Suggestion: Current scenario cost is within reasonable range, consider optimizing postoperative medication plan for further cost control.
```

## Data Specification

### ADRG Rule Table Format

```csv
mdc_code,adrg_code,adrg_name,diagnosis_codes,operation_codes,other_conditions
AB,AB11,Congenital heart disease,Q24.901,38.95,age<=30
...
```

### DRG Payment Standard Format

```csv
drg_code, city, payment_amount, case_type
AB11,杭州市,15600,Adults
AB11,北京市,16800,Adults
...
```

## CLI Commands

| Command | Description |
|---------|-------------|
| `npm run cli` | Start interactive CLI |
| `npm run cli -- --help` | Show help information |
| `npm run cli -- --diagnosis <code> --operations <codes>` | Non-interactive simulation |
| `npm run cli -- --html --output <file>` | Generate HTML report |
| `npm run cli -- --backtest` | Run backtest validation |

## HTML Report Interpretation Guide

The generated HTML report contains the following sections:

### Patient Basic Information Area
- Displays patient gender, age, admission type, primary diagnosis, other diagnoses, and surgical procedures
- Allows quick verification of whether the simulated case information is correct

### Summary Card Area
- **Minimum Payment**: The best payment amount among all scenarios
- **Average Payment**: The average of all scenarios
- **Optimal Scenario**: The recommended scenario after comprehensive evaluation (highlighted in green)

### Scenario Comparison Details Table
| Field | Description |
|-------|-------------|
| # | Scenario number |
| Scenario Name | User-defined scenario name |
| Primary Diagnosis | ICD-10 code and name |
| Surgical Procedure | ICD-9-CM-3 code and name |
| DRG | Diagnosis Related Group code and name |
| MDC | Major Diagnostic Category code |
| Payment Amount | Estimated DRG payment amount (CNY) |
| In-Group Ranking | Ranking within the same group / total cases (percentage) |
| vs Baseline | Savings/overspend compared to the first scenario |
| Status | Grouping success/failure, savings/overspend status |

### Payment Comparison Chart
- ECharts bar chart for intuitive display of cost differences across scenarios
- Green bars indicate the optimal scenario, orange indicates the baseline, blue indicates other scenarios
- Dashed lines indicate the average value

## Backtest Validation Method

Backtest validation is used to evaluate the simulator's grouping accuracy on historical cases.

### Run Backtest

```bash
# Use built-in test data
npm test

# Or run backtest manually
node -e "
const { BacktestValidator } = require('./dist/validators/BacktestValidator');
const { DrgGrouper } = require('./dist/classifiers/DrgGrouper');

async function run() {
  const grouper = new DrgGrouper({ dataPath: './data', cityCode: 'FZS' });
  await grouper.initialize('adrg-rules-sample.csv', 'drg-payment-standards-sample.csv');
  const validator = new BacktestValidator(grouper);
  const cases = require('./data/historical-cases.json');
  const result = await validator.runBacktest(cases);
  console.log(validator.formatAsReport(result));
}
run();
"
```

### Backtest Report Interpretation

The backtest report outputs the following metrics:

- **Total Cases**: Total number of historical cases tested
- **Matched Cases**: Number of cases successfully matched to DRG
- **Accuracy**: Matched cases / total cases (percentage)
- **Pass Status**: Accuracy ≥ 85% is considered passing

### Error Analysis

If accuracy does not meet the standard, the report lists typical error cases:

- **Expected DRG**: The DRG code originally expected for the historical case
- **Actual DRG**: The DRG code actually grouped by the simulator
- **Error Type**: The specific reason for the mismatch
- **Description**: Detailed difference description

### Notes

- Backtest accuracy is limited by the sample rule table (23 ADRG rules)
- A more complete DRG rule database is required in production environments
- Some historical cases may fail to match due to missing surgical procedures (which complies with DRG grouping rules)

## Disclaimer

This tool is for simulation reference only. Actual DRG grouping results are subject to the official medical insurance system. Simulation results do not constitute clinical decision-making basis.

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
