# DRG诊断选择实时分组模拟器

帮助临床医生在填写诊断时，实时模拟不同主次诊断组合的DRG分组结果和医保收入差异。

## 项目简介

基于CN-DRG/CHS-DRG规则，支持诊断组合对比，输出分组结果、权重和预估收入。本工具旨在辅助临床医生在日常诊断填写过程中，快速了解不同诊断组合对DRG分组的影响，从而做出更合理的诊断选择。

## 功能特性

- **实时分组模拟**：输入主诊断、次诊断和手术操作，实时返回DRG分组结果
- **多组合对比**：支持同时对比多个诊断组合的收入差异
- **诊断搜索**：支持ICD-10诊断编码和名称的模糊搜索
- **手术操作匹配**：支持ICD-9-CM-3手术编码和名称的模糊搜索
- **CC/MCC判断**：自动判断次诊断是否为重要并发症或主要并发症
- **权重费率计算**：基于分组结果计算预估医保收入

## 技术架构

- **后端**：Python + FastAPI
- **CLI工具**：Typer + Rich
- **数据**：JSON格式的DRG规则数据
- **前端**：原生HTML/CSS/JavaScript

## 安装

```bash
# 克隆项目
cd drg-simulator

# 安装依赖
pip install -r requirements.txt
```

## 使用方式

### CLI工具

```bash
# 查看帮助
python -m src.cli --help

# 模拟分组（主诊断 + 次诊断 + 手术）
python -m src.cli simulate --main I21.0 -s I10,I25.1 -p 36.06

# 查询MDC列表
python -m src.cli list-mdcs

# 查询指定MDC下的ADRG
python -m src.cli list-adrgs --mdc 01

# 查询指定ADRG下的DRG
python -m src.cli list-drgs --adrg ES31

# 搜索诊断（支持ICD-10编码或名称模糊搜索）
python -m src.cli search --query 急性心梗
python -m src.cli search --query I21

# 搜索手术操作（支持ICD-9-CM-3编码或名称模糊搜索）
python -m src.cli search --type procedure --query 支架
python -m src.cli search -t procedure -q 36.06

# 对比多个诊断组合（用 | 分隔多个组合）
# 格式：主诊断[,次诊断...][;手术...]
python -m src.cli compare -c "I21.0;I10|I21.0;I10,E11.9"

# 带手术操作的对比
python -m src.cli compare -c "I21.0;I10;36.06|I21.0;I10;36.07"

# JSON格式输出（便于程序处理）
python -m src.cli simulate --main I21.0 --json
python -m src.cli list-mdcs --json
```

### Web界面

```bash
# 启动服务
uvicorn src.web:app --reload --port 8000

# 访问 http://localhost:8000
```

Web界面支持：
- 诊断搜索和选择（ICD-10编码/名称模糊搜索）
- 次诊断多选（添加/删除）
- 手术操作多选
- 实时分组模拟
- 多组合对比模式

### API

```bash
# 单次分组模拟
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

# 多组合对比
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

# 查询MDC列表
curl http://localhost:8000/api/v1/mdcs

# 查询指定MDC下的ADRG
curl http://localhost:8000/api/v1/adrgs/MDC01

# 查询指定ADRG下的DRG
curl http://localhost:8000/api/v1/drgs/ES31

# 诊断模糊搜索
curl "http://localhost:8000/api/v1/diagnoses/search?q=心梗"

# 手术操作模糊搜索
curl "http://localhost:8000/api/v1/procedures/search?q=支架"
```

## 常见问题 FAQ

**Q: 分组结果与实际医保结算结果不一致？**
A: 本工具使用简化版DRG规则数据用于演示和辅助理解DRG分组逻辑。实际DRG分组规则以当地医保部门发布的最新政策为准，分组结果仅供参考。

**Q: 如何确定主诊断编码？**
A: 主诊断应选择对本次住院费用影响最大、需要主要治疗的疾病。按医保规定，主诊断一般是导致患者本次住院主要原因的疾病或情况。

**Q: CC和MCC有什么区别？**
A: CC（Complication or Comorbidity）是并发症或合并症，MCC（Major CC）是主要并发症或合并症。MCC对DRG分组权重影响更大，可能导致进入费用更高的DRG组。

**Q: 为什么加了某个次诊断后预估收入反而下降？**
A: 某些次诊断组合可能导致进入不同但权重更低的DRG组，或者触发了MCC规则导致重新分组。建议使用对比功能分析具体差异。

**Q: 支持哪些地区的DRG规则？**
A: 当前版本基于CN-DRG/CHS-DRG通用规则设计，支持各省市DRG付费改革后的规则适配。各地实际规则可能有差异，需要更新data/目录下的规则数据。

**Q: CLI工具无法启动，提示模块找不到？**
A: 确保在项目根目录执行，且已安装requirements.txt中的依赖。尝试：`pip install -r requirements.txt`

**Q: Web界面无法访问？**
A: 检查是否已启动uvicorn服务：`uvicorn src.web:app --reload --port 8000`。确认8000端口未被其他程序占用。

## 数据说明

本项目包含简化版的DRG规则数据，用于演示和辅助理解DRG分组逻辑。实际DRG分组规则以当地医保部门发布为准。

### MDC（主要诊断大类）

- MDC 01：神经系统疾病
- MDC 05：循环系统疾病
- MDC 06：消化系统疾病
- MDC 08：骨骼系统疾病
- MDC 14：妊娠分娩

### 术语说明

- **MDC**：Major Diagnostic Category，主要诊断分类
- **ADRG**：Adjacent DRG，核心DRG组
- **DRG**：Diagnosis Related Group，疾病诊断相关分组
- **CC**：Complication or Comorbidity，并发症或合并症
- **MCC**：Major CC，主要并发症或合并症

## 目录结构

```
drg-simulator/
├── README.md
├── requirements.txt
├── .gitignore
├── buymeacoffee.png
├── src/
│   ├── __init__.py
│   ├── engine.py        # 核心分组引擎
│   ├── rules_loader.py  # 规则数据加载
│   ├── diagnosis_matcher.py   # 诊断匹配
│   ├── procedure_matcher.py   # 手术匹配
│   ├── cc_mcc_judge.py  # CC/MCC判断
│   ├── result_formatter.py    # 结果格式化
│   ├── comparator.py    # 对比分析
│   ├── cli.py           # CLI工具
│   └── web.py           # Web服务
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

## 免责声明

本工具仅供辅助参考使用，不能替代专业医学判断。实际的DRG分组结果以当地医保经办机构的最终审核为准。使用本工具产生的任何决策后果由使用者自行承担。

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
