# PharmaData：基于 Python 的药物数据分析系统
## 项目背景、技术架构、开发进度与后续规划（完整存档）

**文档版本：** v1.0  
**整理日期：** 2026-11-18  
**迁移日期：** 2026-11-18  
**项目暂定名称：** PharmaData  
**项目类型：** 药学数据管理与分析系统  
**主要开发语言：** Python  
**当前开发阶段：** Python 基础学习与数据分析系统规划阶段

---

## 1. 项目背景与总体定位

### 1.1 项目起源

项目最初于 2026 年 10 月 19 日提出。用户希望利用 Python 开发一个药物数据分析系统，将药学专业知识与 Python 数据处理、统计分析和数据可视化技术结合起来。

2026 年 10 月 26 日，项目进一步明确为：**基于 Pandas 的药物信息管理系统 / 药物数据分析系统。** 用户提出希望收集权威药物数据，并以 CSV 格式导出，作为系统的数据基础。

### 1.2 项目暂定名称

`PharmaData`（名称尚未正式确认，暂作为项目开发代号）。

### 1.3 项目定位

建设一个以药学数据为核心、以 Python 为主要开发语言的药物信息管理与分析平台。

- **系统初期重点实现**：药物信息数据管理、CSV/Excel 数据导入、药物数据清洗、药物信息查询、药物分类统计、药物理化性质分析、数据可视化、分析结果导出。
- **中长期逐步扩展**：药物生物活性分析、药物研发实验数据分析、浓度—效应关系分析、IC50 等药理学指标分析、分子描述符计算、机器学习预测、AI 辅助药物研发数据分析。

### 1.4 项目核心思想

整体发展逻辑：
`药物数据收集 → 数据标准化 → 数据存储 → 数据查询 → 统计分析 → 可视化 → 药物研发数据分析 → 机器学习预测`。

项目应当以真实、可靠、可追溯的数据为基础，避免单纯为了增加功能而堆积技术。

---

## 2. 项目目标与核心功能

- **第一阶段（药物信息管理）**：导入、存储、查询、修改、删除、分类管理、数据完整性检查。
- **第二阶段（药物数据分析）**：类别分布统计、理化性质统计、缺失值分析、重复数据检测、异常数据检查、多药物指标比较、相关性分析、可视化、分析结果导出。
- **第三阶段（药物研发实验数据分析）**：化合物生物活性分析、不同实验批次比较、浓度—效应曲线拟合、IC50 估算、实验重复性分析、实验数据质量控制、多化合物综合比较。
- **第四阶段（AI 药物分析）**：分子描述符计算、化合物特征提取、药物性质预测、生物活性预测、机器学习模型训练与评估、预测结果展示。（注意：机器学习结果必须与真实实验数据区分，不能将预测值直接当作实验结果或临床结论。）

---

## 3. 用户背景及项目约束

- **专业背景**：药学本科阶段，已接触药物化学、药理学、药剂学、临床药学、药物合成实验、药物质量分析、药物实验报告撰写。
- **编程基础**：此前学习过 Python 变量、注释、基本数据类型、变量交换、圆周率表示、Pandas 安装与导入、CSV 文件读取；尚未确认是否完整掌握条件判断、循环、函数、面向对象等内容。
- **开发要求**：
  1. 项目应真正能够运行，而非概念性代码。
  2. 采用适合初学者逐步掌握的技术，每个阶段有明确交付成果。
  3. 代码尽量完整可复制运行，解释关键语法与实际作用。
  4. 优先考虑权威数据来源，数据来源、实验条件与质量可追溯。
  5. 不将模拟数据误认为真实实验数据。
  6. 未经用户确认前，不把技术建议当成已确定的架构决策。

---

## 4. 技术栈规划（待逐步确认）

| 技术 | 用途 | 当前状态 |
|---|---|---|
| Python | 核心开发语言 | 已配置（3.13.15） |
| Pandas | 数据处理 | 已安装（2.3.3） |
| NumPy | 数值计算 | 规划中 |
| SQLite | 初期数据存储 | 规划中（建议） |
| PostgreSQL | 后期数据库 | 备选 |
| Matplotlib | 基础可视化 | 规划中 |
| Plotly | 交互式可视化 | 规划中 |
| SciPy / statsmodels | 科学计算与统计分析 | 规划中 |
| scikit-learn | 机器学习 | 规划中 |
| RDKit | 化学信息学（SMILES、描述符、指纹） | 规划中（后期） |
| Streamlit | Python 网页交互界面 | 规划中（建议） |

---

## 5. 系统总体架构（规划）

### 5.1 五层架构
1. **数据来源层**：CSV、Excel、PubChem、ChEMBL、DrugBank、FDA 公开数据。
2. **数据处理层**：Python、Pandas、NumPy（导入、清洗、格式转换、字段标准化、缺失/重复检查）。
3. **数据存储层**：初期考虑 SQLite（药物、靶点、关联、实验、生物活性）。
4. **数据分析层**：SciPy、statsmodels、Matplotlib、Plotly、scikit-learn、RDKit。
5. **用户交互层**：初期考虑 Streamlit（文件上传、查询、筛选、图表、导出、预测展示）。

### 5.2 六大功能模块（规划）
1. 数据总览模块  2. 药物信息管理模块  3. 药物数据查询模块  4. 药物数据分析模块  5. 药物研发实验分析模块  6. AI 药物分析模块

---

## 6. 数据库设计规划（初步建议 5 张核心表）

1. **`drugs`（药物基础信息表）**：`drug_id`, `generic_name`, `generic_name_zh`, `drug_class`, `pharmacological_class`, `dosage_form`, `administration_route`, `indications`, `molecular_formula`, `molecular_weight`, `smiles`, `source`, `source_url`
2. **`targets`（靶点信息表）**：`target_id`, `target_name`, `target_type`, `organism`, `description`, `source_url`
3. **`drug_targets`（药物与靶点关联表）**：`drug_id`, `target_id`, `interaction_type`, `evidence_source`
4. **`experiments`（实验记录表）**：`experiment_id`, `compound_id`, `experiment_type`, `assay_name`, `concentration`, `concentration_unit`, `experiment_date`, `batch_id`, `source`
5. **`activity_results`（生物活性数据表）**：`activity_id`, `experiment_id`, `target_id`, `activity_type`, `activity_value`, `activity_unit`, `replicate`, `data_source`（注：IC50、Ki、Kd 等指标需明确类型、单位及实验条件，不可直接混合比较。）

---

## 7. 药物数据来源与数据规范

- **主要讨论来源**：
  - PubChem (`https://pubchem.ncbi.nlm.nih.gov/`)：初期基础化合物名称、分子式、分子量、SMILES、理化性质。
  - ChEMBL (`https://www.ebi.ac.uk/chembl/`)：化合物生物活性、靶点、IC50/Ki/Kd、实验测定数据。
  - DrugBank (`https://go.drugbank.com/`)：药物与靶点知识（需核查下载权限和许可）。
  - FDA (`https://www.fda.gov/`)：药品批准信息、标签与公开监管信息。
- **已有示例文件记录**：`drug_information_starter.csv`（20 条示例记录、9 字段、UTF-8 BOM，曾用于 Pandas 学习，非逐条核验的权威库，后续需检查实际文件与列名）。

---

## 8. 规划项目目录结构

```text
PharmaData/
├── data/
│   ├── raw/          # 原始药物数据（禁止覆盖）
│   ├── processed/    # 清洗后的数据
│   └── exports/      # 分析结果导出
├── database/         # pharma.db
├── src/              # data_import.py, data_cleaning.py, drug_manager.py, drug_analysis.py, visualization.py, database_manager.py
├── app/              # streamlit_app.py
├── models/           # 后期机器学习模型
├── reports/          # 分析报告
├── tests/            # 测试代码
├── requirements.txt
└── README.md
```

---

## 9. 已确认本地环境与历史记录

- **Windows / PyCharm / PowerShell**
- **历史学习工作目录**：本地 Python 基础学习项目目录（已脱敏）
- **Python 解释器**：本地 `Python 3.13.15` 环境
- **Pip**：`26.2.1`；安装命令建议使用 `python -m pip install <pkg>`。
- **Pandas**：`2.3.3` 已安装；Jupyter Kernel 中 Pandas 导入问题用户已反馈解决。
- **历史代码注意点**：读取 CSV 时需先确认实际列名后再使用 `usecols`，避免 Markdown 转义字符问题。

---

## 10. 长期维护文档规划

建议在项目推进中逐步维护：`README.md`、`PROJECT_STATUS.md`、`TECHNICAL_ARCHITECTURE.md`、`DATABASE_SCHEMA.md`、`DATA_DICTIONARY.md`、`CHANGELOG.md`、`TODO.md`。
