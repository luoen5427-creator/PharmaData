# PharmaData V1.0 项目总结报告

> 发布日期：2026-11-27  
> 版本定位：基于 Python + Pandas + SQLite + Streamlit 的药物基础信息管理与药学数据分析平台（V1.0）

---

## 一、V1.0 达成目标

V1.0 聚焦 **「药物基础信息管理与药学数据分析」**，完整跑通从**原始数据保护 → 外部权威库补齐 → 标准化清洗 → 本地数据库持久化 → 多维查询统计 → 高清可视化导出**的端到端药学数据工作流：

1. **数据分层与可追溯体系**：建立 `data/raw/`（原始只读）、`data/processed/`（增强与清洗产物）、`data/exports/`（分析导出）及 `database/pharma.db`（SQLite 持久化）四层管理。
2. **权威公开数据源接入**：
   - 接入 **FDA openFDA** 官方药品标签接口，实现站内结构化分段解析展示（黑框警告、适应症、用法用量、禁忌、不良反应、药物相互作用、临床药理等）。
   - 接入 **PubChem PUG REST** 免费接口，为初始 20 种临床常用药物全部补齐真实理化性质（CID、分子式、分子量、SMILES、XLogP、TPSA、氢键供/受体数，匹配率 `20 / 20`）。
3. **非破坏性数据清洗与质量报告**：实现中英文列名别名映射、空白与分号多值字段规范化、数值安全转换、重复行标记（默认不静默删除）与结构化清洗报告。
4. **药学理化分析与高清图表导出**：支持给药途径/剂型统计、分子量区间分布、Lipinski 类药五规则初筛（明确区分口服小分子与甘精胰岛素等生物大分子），以及 150 DPI 高清 PNG 图表导出。
5. **本地 SQLite 药库管理**：支持输入英文通用名后自动查询 PubChem 理化性质并一键持久化入库（`UPSERT` 去重更新）与单条删除。

---

## 二、核心模块与代码结构

| 模块文件 | 核心职责 |
|---|---|
| `src/data_import.py` | 多编码 CSV 只读导入、必要字段校验、`data_origin` 标注、分号多值拆分统计、基础质量摘要 |
| `src/pubchem_client.py` | PubChem PUG REST URL 构建、限流批量抓取、字段重命名与数值类型转换 |
| `src/openfda_client.py` | openFDA 药品说明书 JSON 获取、异常保护与中文标题分段解析 |
| `src/data_cleaning.py` | 列名别名标准化、文本与多值分隔符清洗、数值容错、重复标记与清洗报告生成 |
| `src/drug_manager.py` | 关键词模糊搜索、给药途径多选筛选、分子量/XLogP 区间过滤与极值安全滑块边界 |
| `src/drug_analysis.py` | 理化指标汇总统计、分子量区间分组、Lipinski 类药五规则初筛评估 |
| `src/visualization.py` | Matplotlib 药学图表（分子量 vs XLogP 散点图、分子量区间柱状图、Lipinski 统计图）与 PNG 导出 |
| `src/database_manager.py` | SQLite 建表、参数化 `UPSERT`、批量导入、删除与 PubChem 自动查表入库 |
| `app/streamlit_app.py` | 五大交互分页整合（浏览查询、基础统计、药学可视化、数据质量与清洗、SQLite 药库管理） |

---

## 三、质量验证记录

- **单元测试覆盖**：`tests/` 目录覆盖全部 8 个核心业务模块，共 **31 项单元测试**，在 Python `3.13.15` 环境下全部通过（`Ran 31 tests in 0.493s, OK`）。
- **端到端交互验证**：通过 Streamlit `AppTest` 验证 5 个主标签页、默认 SQLite 药库连接、关键词筛选、分子量滑块筛选、站内 openFDA 说明书解析、一键数据清洗及可视化图表切换均无报错运行。

---

## 四、后续演进规划（V2.0 / V3.0）

- **V2.0（药物研发实验数据分析）**：接入 ChEMBL 生物活性数据，扩展 `targets`、`experiments`、`activity_results` 多表结构，实现浓度—效应曲线拟合与 IC50 估算（严格区分单位与实验条件）。
- **V3.0（AI 辅助药物分析）**：引入 RDKit 分子描述符与 scikit-learn 预测模型，严格以 `data_origin = 'predicted'` 区分预测值与真实实验结论。
