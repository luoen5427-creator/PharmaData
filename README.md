# PharmaData：基于 Python 的药物基础信息管理与药学数据分析平台

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.67.0-FF4B4B.svg)](https://streamlit.io/)
[![Pandas](https://img.shields.io/badge/Pandas-2.3.3-150458.svg)](https://pandas.pydata.org/)
[![SQLite](https://img.shields.io/badge/SQLite-Built--in-003B57.svg)](https://www.sqlite.org/)

**PharmaData** 是一个面向药学学习与药学信息分析场景的开源 Python 数据平台。**V1.0** 聚焦于**药物基础信息管理、理化性质分析、权威来源追溯与可视化展示**，遵循严格的数据分层与可追溯规范。

---

## 核心功能亮点（V1.0）

1. **📋 药物信息浏览与多条件查询**
   - 支持切换本地 **SQLite 药库**、增强样本 CSV、原始样本 CSV 或上传自定义 CSV（自动兼容 `UTF-8-SIG` / `UTF-8` / `GBK` 编码）。
   - 支持中英文药名/药理分类/适应症关键词模糊搜索、分号多值给药途径筛选与动态分子量区间滑块筛选。
   - **单药详情卡片**：展示基础用药信息、PubChem 理化参数与 SMILES，并支持一键**站内解析 FDA openFDA 官方药品说明书**。
2. **📊 基础统计概览与类药性初筛**
   - 自动拆分统计给药途径与常见剂型分布。
   - 汇总分子量、`XLogP`、`TPSA`、氢键供体/受体数统计指标，提供 **Lipinski 类药五规则初筛**（并区分传统口服小分子与生物大分子）。
3. **📈 药学图表可视化与高清导出**
   - 绘制 **分子量 vs XLogP 散点图**（叠加 `MW = 500`、`XLogP = 5` 阈值参考线与小分子聚焦开关）、分子量区间分布柱状图、Lipinski 初筛统计图。
   - 所有图表均支持一键下载 **150 DPI 高清 PNG**，可直接用于实验报告或演示文稿。
4. **🔍 数据质量检查与非破坏性清洗**
   - 实时统计各列缺失值与重复行，提供一键站内标准化清洗（中英文列名映射、空白与中文分号规范、数值安全转换、重复行标记与清洗报告）及清洗结果导出。
5. **🗄️ 本地 SQLite 药库管理**
   - 输入英文通用名（如 `caffeine`、`morphine`）即可自动从 **PubChem** 获取理化性质并持久化存入本地 `database/pharma.db`（支持 `UPSERT` 防重复更新与单条删除）。

---

## 项目目录结构

```text
PharmaData/
├── app/
│   └── streamlit_app.py         # Streamlit 网页主入口（五大交互分页）
├── data/
│   ├── raw/                     # 原始药物数据（只读保护，禁止覆盖）
│   ├── processed/               # PubChem 增强与清洗后的数据集
│   └── exports/                 # 分析结果导出目录
├── database/
│   └── pharma.db                # 本地 SQLite 药物数据库（含初始 20 种药物）
├── docs/
│   ├── PROJECT_CHARTER.md       # 项目整体规划与五层架构设计
│   ├── TODO_AND_DECISIONS.md    # 架构决策记录与分优先级待办清单
│   └── V1_RELEASE_SUMMARY.md    # V1.0 阶段性项目总结报告
├── src/
│   ├── __init__.py
│   ├── data_import.py           # 多编码 CSV 只读导入与基础质量摘要
│   ├── data_cleaning.py         # 字段规范化、多值清洗与结构化清洗报告
│   ├── database_manager.py      # SQLite 建表、UPSERT 入库与 PubChem 自动入库
│   ├── drug_analysis.py         # 理化性质汇总、分子量区间分布与 Lipinski 评估
│   ├── drug_manager.py          # 多条件查询筛选与安全滑块边界计算
│   ├── openfda_client.py        # FDA openFDA 官方说明书 JSON 站内解析
│   ├── pubchem_client.py        # PubChem PUG REST 理化性质拉取与合并
│   └── visualization.py         # Matplotlib 药学图表绘制与 PNG 导出
├── tests/                       # 8 个模块共 31 项单元测试
├── requirements.txt
└── README.md
```

---

## 快速开始

### 1. 安装依赖

```bash
python -m pip install -r requirements.txt
```

### 2. 启动 Streamlit 网页应用

```bash
python -m streamlit run app/streamlit_app.py
```

启动后浏览器将自动打开 `http://localhost:8501`。

### 3. 运行全部单元测试

```bash
python -m unittest discover -s tests -v
```

### 4. 可选：重新执行数据流水线脚本

```bash
# 重新从 PubChem 拉取理化性质生成 data/processed/drugs_enriched.csv
python src/pubchem_client.py

# 重新执行标准化清洗生成 data/processed/drugs_cleaned.csv
python src/data_cleaning.py

# 使用清洗后数据重新初始化本地 database/pharma.db
python src/database_manager.py
```

---

## 药学数据规范与免责声明

- **原始数据保护**：`data/raw/` 下文件仅作只读来源，所有处理与清洗结果均输出到 `data/processed/` 或 `database/pharma.db`。
- **数据来源与性质区分**：通过 `data_origin` 明确区分公开权威库（`public_database`）、实验数据（`experimental`）、模拟数据（`simulated`）与预测结果（`predicted`）。
- **临床免责声明**：内置样本与接口摘要来源于 FDA openFDA 及 PubChem 公开数据，仅用于药学学习与数据分析展示，**不得替代完整官方药品说明书或临床用药决策**。

---

## 演进路线图

- [x] **V1.0**：药物基础信息管理、PubChem/openFDA 接入、数据清洗、理化分析、Matplotlib 可视化与 SQLite 持久化
- [ ] **V2.0**：药物研发实验数据分析（ChEMBL 生物活性、多表关联、浓度—效应曲线拟合与 IC50 估算）
- [ ] **V3.0**：AI 药物分析（RDKit 分子描述符与 scikit-learn 性质/活性预测）
