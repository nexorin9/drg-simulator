# DRG 实时分组模拟器

> 在医生工作站嵌入「What-if」DRG 分组模拟引擎。输入当前诊断+手术操作组合，实时输出「预计入组+支付额+组内排位」，辅助优化临床路径。

## 项目简介

本工具帮助医生在不开医嘱的前提下，看到临床决策对 DRG 结果的影响。通过输入患者诊断和手术操作组合，实时模拟 DRG 分组结果、预计支付金额及组内排位，为临床路径优化提供数据支撑。

## 核心功能

- **What-if 分组模拟**：输入诊断+手术组合，实时输出 DRG 分组结果
- **多方案对比**：支持同时模拟多个临床方案，直观对比差异
- **支付额预估**：基于各地市 DRG 支付标准，计算预计自付/统筹金额
- **组内排位分析**：展示同组病例的分布情况，辅助理解费用合理性
- **CLI 交互界面**：命令行工具，操作便捷
- **HTML 可视化报告**：生成美观的模拟结果卡片，支持分享

## 技术栈

- **运行时**：Node.js
- **语言**：TypeScript
- **数据处理**：xlsx, csv-parser
- **规则引擎**：json-logic
- **模板引擎**：EJS
- **终端美化**：chalk, ora

## 目录结构

```
drg-simulator/
├── data/                  # 数据文件目录
│   ├── adrg-rules-sample.csv    # ADRG 规则表示例
│   ├── drg-payment-standards-sample.csv  # DRG 支付标准示例
│   ├── test-cases.json         # 测试用例
│   └── historical-cases.json  # 历史数据（回测用）
├── templates/             # HTML 模板目录
│   └── simulator-card.ejs      # 模拟结果卡片模板
├── src/                   # 源代码目录
│   ├── types/             # 类型定义
│   ├── classifiers/       # MDC/先期分组分类器
│   ├── loaders/           # 数据加载器
│   ├── engines/           # 分组引擎
│   ├── cli/               # CLI 工具
│   └── generators/        # 报告生成器
├── .gitignore
├── .env.example
├── package.json
├── tsconfig.json
└── README.md
```

## 快速开始

### 安装依赖

```bash
npm install
```

### 构建项目

```bash
npm run build
```

### 运行 CLI

```bash
# 交互模式
npm run cli

# 非交互模式（指定参数）
npm run cli -- --diagnosis J18.901 --operations 31.1xxx
```

### 生成 HTML 报告

```bash
npm run cli -- --html --output report.html
```

## 使用示例

```
$ npm run cli

? 请输入患者主诊断编码（如 J18.901）: J18.901
? 请输入手术操作编码（如 31.1xxx，可多选用逗号分隔）: 31.1xxx
? 请选择支付标准地市: 杭州市

正在模拟 DRG 分组...

✓ 预计入组: ES31 (呼吸系统感染/炎症, 含手术操作)
✓ 支付金额: ¥12,450 (杭州市 DRG 标准)
✓ 组内排位: 第 45% 分位 (费用略低于同组平均水平)

建议: 当前方案费用处于合理范围，可考虑优化术后用药方案进一步控费。
```

## 数据说明

### ADRG 规则表格式

```csv
mdc_code,adrg_code,adrg_name,diagnosis_codes,operation_codes,other_conditions
AB,AB11,先天性心脏病,Q24.901,38.95,age<=30
...
```

### DRG 支付标准格式

```csv
drg_code, city, payment_amount, case_type
AB11,杭州市,15600,Adults
AB11,北京市,16800,Adults
...
```

## CLI 命令

| 命令 | 说明 |
|------|------|
| `npm run cli` | 启动交互式 CLI |
| `npm run cli -- --help` | 显示帮助信息 |
| `npm run cli -- --diagnosis <code> --operations <codes>` | 非交互式模拟 |
| `npm run cli -- --html --output <file>` | 生成 HTML 报告 |
| `npm run cli -- --backtest` | 运行回测验证 |

## HTML 报告解读指南

生成的 HTML 报告包含以下部分：

### 患者基本信息区
- 显示患者性别、年龄、入院类型、主诊断、其他诊断和手术操作
- 便于快速确认模拟的病例信息是否正确

### 摘要卡片区
- **最低支付额**：所有方案中最优的支付金额
- **平均支付额**：所有方案的平均值
- **最优方案**：综合评估后推荐的方案（绿色高亮）

### 方案对比详情表
| 字段 | 说明 |
|------|------|
| # | 方案序号 |
| 方案名称 | 用户定义的方案名称 |
| 主诊断 | ICD-10 编码和名称 |
| 手术操作 | ICD-9-CM-3 编码和名称 |
| DRG | 诊断相关组编码和名称 |
| MDC | 主要诊断大类编码 |
| 支付额 | 预计 DRG 支付金额（元） |
| 组内排名 | 同组内排名/总病例数（百分比） |
| 与基线对比 | 与第一个方案的节省/超支金额 |
| 状态 | 分组成功/失败、节省/超支状态 |

### 支付额对比图
- ECharts 柱状图，直观展示各方案费用差异
- 绿色柱表示最优方案，橙色表示基线方案，蓝色表示其他方案
- 虚线表示平均值

## 回测验证方法

回测验证用于评估模拟器在历史病例上的分组准确性。

### 运行回测

```bash
# 使用内置测试数据
npm test

# 或手动运行回测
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

### 回测报告解读

回测报告会输出以下指标：

- **总病例数**：测试的历史病例总数
- **匹配病例数**：成功匹配到 DRG 的病例数
- **准确率**：匹配病例数 / 总病例数（百分比）
- **是否达标**：准确率 ≥ 85% 为达标

### 误差分析

如果准确率未达标，报告会列出典型错误案例：

- **期望 DRG**：历史病例原本预期的 DRG 编码
- **实际 DRG**：模拟器实际分组的 DRG 编码
- **错误类型**：不匹配的具体原因
- **说明**：详细的差异描述

### 注意事项

- 回测准确率受限于示例规则表（23条 ADRG 规则）
- 实际生产环境需要更完整的 DRG 规则库
- 部分历史病例可能因为缺少手术操作而无法匹配（符合 DRG 分组规则）

## 免责声明

本工具仅供模拟参考，实际 DRG 分组结果以医保局官方系统为准。模拟结果不作为临床决策依据。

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
