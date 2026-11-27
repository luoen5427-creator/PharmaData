# PharmaData 待办事项与待确认决策

> 整理日期：2026-11-18  
> 最近更新：2026-11-27

---

## 一、架构与范围决策记录

| 决策事项 | 当前决定 / 建议 | 确认状态 |
|---|---|---|
| 项目正式名称 | PharmaData | 已确认 |
| 第一版业务方向 | 药物基础信息分析 | 已确认 |
| 第一版运行形式 | Streamlit 网页应用（Python + Pandas） | 已确认 |
| 第一版起始数据 | `data/raw/drug_information_starter.csv`（20 条公开样本，后续补充 PubChem 理化数据） | 已确认 |
| 当前 Python 掌握程度 | 已学过条件判断、循环、列表/字典（需随项目逐步复习巩固） | 已确认 |
| 初期数据库 | SQLite（`database/pharma.db`，单表 `drugs`） | 已确认 |
| 后期数据库 | PostgreSQL | 待确认（备选） |
| 首要公开数据来源 | PubChem（V1.0 已接入理化性质） / ChEMBL（V2.0 活性分析） | V1.0 已确认 |
| 第一版是否加入 AI | 暂不加入 | 建议 |
| 是否接入真实实验数据 | 后期（V2.0）加入 | 待确认 |
| 部署与用户管理 | 本地运行，V1.0 暂不设用户管理 | 建议 |

---

## 二、分优先级待办清单

### 第一优先级：明确 V1.0 项目范围
- [x] 确认项目正式名称（`PharmaData`）
- [x] 确认第一版核心方向（药物基础信息分析）
- [x] 确认第一版是否采用 Streamlit（是，直接搭建）
- [x] 检查历史 `drug_information_starter.csv` 是否存在及实际字段、编码、质量（已复制到 `data/raw/`，20 条记录 9 字段）
- [x] 确认第一版需要补充展示的统计指标（给药途径/剂型分布、理化性质均值/中位数/最值、分子量区间分布、Lipinski 五规则初筛）

### 第二优先级：完善数据基础
- [x] 确定主要公开数据来源并核对使用许可（V1.0 接入 PubChem PUG REST + FDA openFDA）
- [x] 获取真实公开药物数据并补充理化字段（已通过 `src/pubchem_client.py` 生成 `data/processed/drugs_enriched.csv`，20/20 条匹配成功）
- [x] 设计统一字段规范与数据清洗流程（已实现非破坏性清洗、别名映射与清洗报告，生成 `data/processed/drugs_cleaned.csv`）
- [x] 建立 `data/raw/` 与 `data/processed/` 分层管理

### 第三优先级：完成 V1.0 基础功能
- [x] 编写数据导入模块 (`src/data_import.py`)
- [x] 编写数据清洗模块 (`src/data_cleaning.py`)
- [x] 编写药物信息查询模块 (`src/drug_manager.py`)
- [x] 编写数据统计模块 (`src/drug_analysis.py`)
- [x] 编写可视化模块 (`src/visualization.py`)
- [x] 实现分析结果导出（已在 `app/streamlit_app.py` 实现筛选结果 CSV 导出）

### 第四优先级：系统化开发
- [x] 完善项目目录与 `requirements.txt`（已建立基础目录与首版 `requirements.txt`、`README.md`）
- [x] 建立 SQLite 数据库与表结构并实现读写（已实现 `src/database_manager.py` 与 `database/pharma.db`，支持 PubChem 自动查表入库与删除）
- [x] 建立 Streamlit 页面并整合首版导入/查询/基础统计模块 (`app/streamlit_app.py`)
- [x] 编写基础测试 (`tests/` 全部模块单元测试)

### 第五优先级：高级功能（V2.0 / V3.0）
- [ ] 接入 ChEMBL、药物活性分析与浓度—效应曲线拟合（IC50）
- [ ] 接入 RDKit 与 scikit-learn 实现机器学习预测与评估
