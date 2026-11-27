"""PharmaData V1.0 首版 Streamlit 网页应用（药物基础信息管理与分析）。

运行方式（在项目根目录 PharmaData 下执行）：
    streamlit run app/streamlit_app.py
"""

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

# 确保从任何目录启动 Streamlit 时，都能正确找到 src/ 下的模块
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_cleaning import clean_drug_data  # noqa: E402
from src.data_import import (  # noqa: E402
    CORE_DRUG_COLUMNS,
    DEFAULT_RAW_DATA_PATH,
    count_semicolon_values,
    load_drug_data,
    split_semicolon_values,
    summarize_dataset,
)
from src.database_manager import (  # noqa: E402
    DEFAULT_DB_PATH,
    delete_drug_by_name,
    fetch_and_save_drug_from_pubchem,
    load_drugs_from_db,
)
from src.drug_analysis import (  # noqa: E402
    build_molecular_weight_bins,
    evaluate_lipinski_rule,
    has_physicochemical_columns,
    summarize_physicochemical_properties,
)
from src.drug_manager import filter_drugs, get_slider_bounds  # noqa: E402
from src.openfda_client import fetch_openfda_label  # noqa: E402
from src.pubchem_client import DEFAULT_ENRICHED_DATA_PATH  # noqa: E402
from src.visualization import (  # noqa: E402
    figure_to_png_bytes,
    plot_lipinski_summary_bar,
    plot_mw_distribution_bar,
    plot_mw_vs_xlogp_scatter,
)

# 页面基础配置
st.set_page_config(
    page_title="PharmaData | 药物基础信息分析平台",
    page_icon="💊",
    layout="wide",
)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_fetch_openfda_label(url: str) -> dict:
    """缓存 openFDA 接口解析结果（1 小时），避免重复请求网络。"""
    return fetch_openfda_label(url)


def render_openfda_label_viewer(source_url: str, drug_key: str) -> None:
    """在单药详情卡片内提供 openFDA 官方说明书站内解析与分段展示。"""
    clean_url = str(source_url).strip()
    if not clean_url:
        return

    if "loaded_openfda_labels" not in st.session_state:
        st.session_state["loaded_openfda_labels"] = {}

    st.markdown("#### 📄 FDA 官方说明书站内解析（openFDA）")
    col_btn, col_tip = st.columns([1, 2])
    with col_btn:
        clicked = st.button(
            "站内解析官方说明书",
            key=f"btn_openfda_{drug_key}",
            type="primary",
        )
    with col_tip:
        st.caption(f"数据取自 openFDA 官方 JSON 接口（[查看原始 JSON 接口]({clean_url})）")

    if clicked:
        with st.spinner("正在从 FDA openFDA 接口获取并解析说明书..."):
            try:
                parsed = cached_fetch_openfda_label(clean_url)
                st.session_state["loaded_openfda_labels"][clean_url] = parsed
            except Exception as exc:
                st.error(f"站内解析失败：{exc}")
                return

    parsed_data = st.session_state["loaded_openfda_labels"].get(clean_url)
    if not parsed_data:
        st.info("点击上方「站内解析官方说明书」按钮，即可把原始 JSON 排版成可读的中文分段摘要。")
        return

    meta = parsed_data["metadata"]
    st.success(
        f"**官方记录信息**：商品名 `{meta['brand_name']}` ｜ 生产商 `{meta['manufacturer_name']}` ｜ "
        f"说明书版本日期 `{meta['effective_time']}` ｜ 接口更新 `{meta['last_updated']}`"
    )

    sections = parsed_data["sections"]
    if not sections:
        st.warning("该条官方记录中暂未包含标准说明书文本段落。")
        return

    for idx, section in enumerate(sections):
        is_boxed = section["key"] == "boxed_warning"
        # 默认展开前两个关键段落（如黑框警告或适应症），其余折叠避免页面过长
        expanded = is_boxed or idx < 2
        with st.expander(section["title"], expanded=expanded):
            if is_boxed:
                st.error(section["content"])
            else:
                st.write(section["content"])

    if meta.get("disclaimer"):
        st.caption(f"openFDA 官方免责声明：{meta['disclaimer']}")


def render_physicochemical_section(row: pd.Series) -> None:
    """在单药详情卡片内展示 PubChem 理化性质与分子结构信息。"""
    has_pubchem = any(
        pd.notna(row.get(col))
        for col in ("pubchem_cid", "molecular_formula", "molecular_weight")
    )
    if not has_pubchem:
        return

    st.markdown("#### 🧪 理化性质与结构信息（PubChem）")
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("分子式", str(row.get("molecular_formula") or "未提供"))

    mw_val = pd.to_numeric(row.get("molecular_weight"), errors="coerce")
    p2.metric("分子量 (g/mol)", f"{mw_val:.2f}" if pd.notna(mw_val) else "未提供")

    xlogp_val = pd.to_numeric(row.get("xlogp"), errors="coerce")
    p3.metric("XLogP", f"{xlogp_val:.2f}" if pd.notna(xlogp_val) else "未提供")

    tpsa_val = pd.to_numeric(row.get("tpsa"), errors="coerce")
    p4.metric("TPSA (Å²)", f"{tpsa_val:.1f}" if pd.notna(tpsa_val) else "未提供")

    hbd = pd.to_numeric(row.get("h_bond_donor_count"), errors="coerce")
    hba = pd.to_numeric(row.get("h_bond_acceptor_count"), errors="coerce")
    hbd_str = str(int(hbd)) if pd.notna(hbd) else "未提供"
    hba_str = str(int(hba)) if pd.notna(hba) else "未提供"

    cid = pd.to_numeric(row.get("pubchem_cid"), errors="coerce")
    cid_str = str(int(cid)) if pd.notna(cid) else "未提供"
    pubchem_url = row.get("pubchem_url", "")
    fetched_at = row.get("pubchem_fetched_at", "未知")

    meta_line = f"- **PubChem CID**：`{cid_str}` ｜ **氢键供体 / 受体**：`{hbd_str} / {hba_str}` ｜ **拉取时间**：`{fetched_at}`"
    if pd.notna(pubchem_url) and str(pubchem_url).strip():
        meta_line += f" ｜ [打开 PubChem 化合物主页]({pubchem_url})"
    st.markdown(meta_line)

    smiles = row.get("smiles", "")
    if pd.notna(smiles) and str(smiles).strip():
        st.markdown("- **SMILES**：")
        st.code(str(smiles), language=None)


def render_drug_detail_card(row: pd.Series) -> None:
    """以清晰卡片形式展示单条药物的详细信息。"""
    en_name = row.get("generic_name_en", "未提供")
    zh_name = row.get("generic_name_zh", "未提供")
    st.subheader(f"{zh_name}（{en_name}）")

    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown(f"- **药理分类**：`{row.get('pharmacological_class', '未提供')}`")
        st.markdown(f"- **示例剂型**：`{row.get('example_dosage_forms', '未提供')}`")
        st.markdown(f"- **给药途径**：`{row.get('route', '未提供')}`")
        st.markdown(f"- **数据性质**：`{row.get('data_origin', '未标注')}`")
    with col_right:
        st.markdown(f"- **适应症摘要**：{row.get('label_indication_summary', '未提供')}")
        st.markdown(f"- **数据来源**：{row.get('source_dataset', '未提供')}")
        source_url = row.get("official_source_url", "")
        if pd.notna(source_url) and str(source_url).strip():
            st.markdown(f"- **原始 API 接口**：[打开原始 JSON]({source_url})")

    safety_note = row.get("safety_note_for_database", "")
    if pd.notna(safety_note) and str(safety_note).strip():
        st.warning(f"**安全提示**：{safety_note}")

    render_physicochemical_section(row)

    source_url = row.get("official_source_url", "")
    if pd.notna(source_url) and str(source_url).strip():
        render_openfda_label_viewer(str(source_url), drug_key=str(en_name))


def main() -> None:
    st.title("💊 PharmaData：药物基础信息管理与分析平台（V1.0）")
    st.caption(
        "当前阶段聚焦「药物基础信息分析」：支持只读导入原始数据、多条件查询、分类统计、数据质量检查与结果导出。"
    )

    # ---------------- 侧边栏：数据来源与筛选条件 ----------------
    st.sidebar.header("1. 数据来源")
    source_options = [
        "本地 SQLite 数据库（pharma.db）",
        "增强样本数据（含 PubChem 理化性质）",
        "原始样本数据（仅基础字段）",
        "上传本地 CSV 文件",
    ]
    if DEFAULT_DB_PATH.exists():
        default_index = 0
    elif DEFAULT_ENRICHED_DATA_PATH.exists():
        default_index = 1
    else:
        default_index = 2

    source_mode = st.sidebar.radio(
        "选择数据加载方式",
        options=source_options,
        index=default_index,
    )

    uploaded_file = None
    if source_mode == "上传本地 CSV 文件":
        uploaded_file = st.sidebar.file_uploader("请上传 UTF-8 或 GBK 编码的 CSV 文件", type=["csv"])
        if uploaded_file is None:
            st.info("请在左侧边栏上传一个 `.csv` 药物数据文件，或切换回项目内置数据。")
            return

    dataset_key = "raw"
    try:
        if source_mode == "本地 SQLite 数据库（pharma.db）":
            df = load_drugs_from_db(DEFAULT_DB_PATH)
            dataset_key = f"sqlite_{len(df)}"
            st.sidebar.success(f"已连接 SQLite 药库：`database/pharma.db`（{len(df)} 条）")
        elif source_mode == "增强样本数据（含 PubChem 理化性质）":
            df = load_drug_data(
                source=DEFAULT_ENRICHED_DATA_PATH,
                required_columns=CORE_DRUG_COLUMNS,
                default_data_origin="public_database",
            )
            dataset_key = "enriched"
            st.sidebar.success("已加载增强数据：`data/processed/drugs_enriched.csv`")
        elif source_mode == "原始样本数据（仅基础字段）":
            df = load_drug_data(
                source=DEFAULT_RAW_DATA_PATH,
                required_columns=CORE_DRUG_COLUMNS,
                default_data_origin="public_database",
            )
            dataset_key = "raw"
            st.sidebar.success("已加载原始样本：`data/raw/drug_information_starter.csv`")
        else:
            df = load_drug_data(
                source=uploaded_file,
                default_data_origin="user_uploaded",
            )
            dataset_key = f"upload_{uploaded_file.name}_{getattr(uploaded_file, 'size', 0)}"
            st.sidebar.success(f"已加载上传文件：`{uploaded_file.name}`")
    except Exception as exc:
        st.error(f"数据加载失败：{exc}")
        return

    st.sidebar.header("2. 查询与筛选")
    keyword = st.sidebar.text_input(
        "关键词搜索",
        placeholder="例如：阿司匹林 / NSAID / oral / pain",
    )

    route_options = split_semicolon_values(df["route"]) if "route" in df.columns else []
    selected_routes = st.sidebar.multiselect(
        "按给药途径筛选（可多选）",
        options=route_options,
        default=[],
    )

    mw_range = None
    mw_bounds = get_slider_bounds(df, "molecular_weight", decimals=2)
    if mw_bounds is not None and mw_bounds[0] < mw_bounds[1]:
        min_mw, max_mw = mw_bounds
        selected_mw = st.sidebar.slider(
            "按分子量区间筛选 (g/mol)",
            min_value=min_mw,
            max_value=max_mw,
            value=(min_mw, max_mw),
            key=f"mw_slider_{dataset_key}",
        )
        # 仅在用户主动缩窄范围时启用数值过滤，避免默认视图误过滤缺失值行
        if selected_mw != (min_mw, max_mw):
            mw_range = selected_mw

    filtered_df = filter_drugs(
        df,
        keyword=keyword,
        selected_routes=selected_routes,
        mw_range=mw_range,
    )
    summary = summarize_dataset(df)

    # ---------------- 药学数据规范提示 ----------------
    st.info(
        "📌 **数据规范与安全提示**：系统对 `data/raw/` 下的原始文件仅做只读加载，不会修改原始数据。"
        "内置样本来源于 FDA openFDA 公开标签摘要，仅用于学习与基础分析展示，不能替代完整官方药品说明书或临床用药决策。"
    )

    # ---------------- 顶部核心指标 ----------------
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("总药物记录数", summary["row_count"])
    m2.metric("当前筛选命中数", len(filtered_df))
    m3.metric("数据字段数", summary["column_count"])
    m4.metric("缺失值 / 重复行", f"{summary['total_missing']} / {summary['duplicate_rows']}")

    # ---------------- 主功能分页 ----------------
    tab_browse, tab_stats, tab_viz, tab_quality, tab_db = st.tabs(
        [
            "📋 药物信息浏览与查询",
            "📊 基础统计概览",
            "📈 药学图表可视化",
            "🔍 数据质量检查",
            "🗄️ 药库管理（SQLite）",
        ]
    )

    with tab_browse:
        st.subheader("药物列表")
        st.dataframe(filtered_df, width="stretch", hide_index=True)

        # 结果导出（使用 utf-8-sig，确保 Windows Excel 打开中文不乱码）
        csv_bytes = filtered_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="📥 导出当前筛选结果为 CSV",
            data=csv_bytes,
            file_name="pharmadata_filtered_drugs.csv",
            mime="text/csv",
        )

        st.divider()
        st.subheader("单药详情卡片")
        if filtered_df.empty:
            st.warning("当前筛选条件下没有匹配的药物记录，请放宽关键词或筛选条件。")
        elif "generic_name_en" in filtered_df.columns:
            option_indices = list(filtered_df.index)

            def _format_option(idx: int) -> str:
                row = filtered_df.loc[idx]
                zh = row.get("generic_name_zh", "")
                en = row.get("generic_name_en", "")
                return f"{zh} ({en})" if zh else str(en)

            chosen_idx = st.selectbox(
                "选择要查看详情的药物",
                options=option_indices,
                format_func=_format_option,
            )
            render_drug_detail_card(filtered_df.loc[chosen_idx])

    with tab_stats:
        st.subheader("药学基础维度分布统计（基于当前数据集）")
        col_a, col_b = st.columns(2)

        with col_a:
            st.markdown("**给药途径分布（按分号拆分统计）**")
            if "route" in filtered_df.columns and not filtered_df.empty:
                route_stats = count_semicolon_values(filtered_df["route"])
                st.dataframe(route_stats, width="stretch", hide_index=True)
                st.bar_chart(route_stats.set_index("项目")["药物数量"])
            else:
                st.info("当前数据缺少 `route` 列或筛选结果为空。")

        with col_b:
            st.markdown("**常见剂型分布（按分号拆分统计）**")
            if "example_dosage_forms" in filtered_df.columns and not filtered_df.empty:
                form_stats = count_semicolon_values(filtered_df["example_dosage_forms"])
                st.dataframe(form_stats, width="stretch", hide_index=True)
                st.bar_chart(form_stats.set_index("项目")["药物数量"])
            else:
                st.info("当前数据缺少 `example_dosage_forms` 列或筛选结果为空。")

        st.divider()
        st.subheader("🧪 药物理化性质统计与类药性初筛")
        if filtered_df.empty:
            st.info("当前筛选结果为空，暂无理化性质统计。")
        elif not has_physicochemical_columns(filtered_df):
            st.info(
                "当前数据集不含理化性质列。请在左侧选择「增强样本数据（含 PubChem 理化性质）」，或运行 `src/pubchem_client.py` 生成。"
            )
        else:
            phys_summary = summarize_physicochemical_properties(filtered_df)
            mw_bins = build_molecular_weight_bins(filtered_df)

            col_p1, col_p2 = st.columns(2)
            with col_p1:
                st.markdown("**理化指标汇总统计**")
                st.dataframe(phys_summary, width="stretch", hide_index=True)
            with col_p2:
                st.markdown("**分子量区间分布**")
                st.dataframe(mw_bins, width="stretch", hide_index=True)
                if not mw_bins.empty:
                    st.bar_chart(mw_bins.set_index("分子量区间")["药物数量"])

            lipinski_df = evaluate_lipinski_rule(filtered_df)
            if not lipinski_df.empty:
                st.markdown("**Lipinski 类药五规则初筛（MW ≤ 500, XLogP ≤ 5, HBD ≤ 5, HBA ≤ 10）**")
                st.caption(
                    "药学提示：Lipinski 五规则主要适用于传统口服小分子药物；甘精胰岛素等多肽生物大分子或大环内酯类（如阿奇霉素）天然超出阈值，属于合理药学特征而非异常错误数据。"
                )
                st.dataframe(lipinski_df, width="stretch", hide_index=True)

    with tab_viz:
        st.subheader("📈 药学理化可视化图表（支持高清 PNG 导出）")
        if filtered_df.empty:
            st.info("当前筛选结果为空，暂无可绘制图表。")
        elif not has_physicochemical_columns(filtered_df):
            st.info(
                "当前数据集不含理化性质列。请在左侧选择「增强样本数据（含 PubChem 理化性质）」后查看药学可视化图表。"
            )
        else:
            opt1, opt2 = st.columns(2)
            with opt1:
                focus_small_mol = st.checkbox(
                    "散点图聚焦小分子视图（MW ≤ 1000，避免大分子拉宽横轴）",
                    value=True,
                )
            with opt2:
                show_labels = st.checkbox("在散点旁标注药物名称", value=True)

            try:
                fig_scatter = plot_mw_vs_xlogp_scatter(
                    filtered_df,
                    max_mw=1000.0 if focus_small_mol else None,
                    annotate=show_labels,
                )
                scatter_png = figure_to_png_bytes(fig_scatter)
                st.pyplot(fig_scatter)
                plt.close(fig_scatter)
                st.download_button(
                    label="📥 下载「分子量 vs XLogP 散点图」(PNG)",
                    data=scatter_png,
                    file_name="pharmadata_mw_vs_xlogp.png",
                    mime="image/png",
                )
            except ValueError as exc:
                st.info(str(exc))

            st.divider()
            col_v1, col_v2 = st.columns(2)
            with col_v1:
                try:
                    fig_mw = plot_mw_distribution_bar(filtered_df)
                    mw_png = figure_to_png_bytes(fig_mw)
                    st.pyplot(fig_mw)
                    plt.close(fig_mw)
                    st.download_button(
                        label="📥 下载「分子量区间分布图」(PNG)",
                        data=mw_png,
                        file_name="pharmadata_mw_distribution.png",
                        mime="image/png",
                    )
                except ValueError as exc:
                    st.info(str(exc))

            with col_v2:
                try:
                    fig_ro5 = plot_lipinski_summary_bar(filtered_df)
                    ro5_png = figure_to_png_bytes(fig_ro5)
                    st.pyplot(fig_ro5)
                    plt.close(fig_ro5)
                    st.download_button(
                        label="📥 下载「Lipinski 初筛统计图」(PNG)",
                        data=ro5_png,
                        file_name="pharmadata_lipinski_summary.png",
                        mime="image/png",
                    )
                except ValueError as exc:
                    st.info(str(exc))

    with tab_quality:
        st.subheader("原始数据集质量检查报告")
        col_q1, col_q2 = st.columns(2)

        with col_q1:
            st.markdown("**各字段缺失值统计**")
            missing_df = pd.DataFrame(
                [
                    {"字段名": col, "缺失数量": cnt}
                    for col, cnt in summary["missing_counts"].items()
                ]
            )
            st.dataframe(missing_df, width="stretch", hide_index=True)

        with col_q2:
            st.markdown("**数据基本信息**")
            st.write(f"- **总记录数**：{summary['row_count']}")
            st.write(f"- **总字段数**：{summary['column_count']}")
            st.write(f"- **完全重复行**：{summary['duplicate_rows']}")
            if "data_origin" in df.columns:
                origins = ", ".join(df["data_origin"].dropna().astype(str).unique())
                st.write(f"- **data_origin 标记**：`{origins}`")
            st.write("- **字段列表**：")
            st.code(", ".join(summary["columns"]))

        st.divider()
        st.subheader("🧹 统一字段规范与非破坏性数据清洗")
        st.caption(
            "对当前加载的数据执行副本清洗（统一列名别名、清理空格、规范分号多值字段、校验数值列与重复行），不会修改原始文件。"
        )
        drop_dups = st.checkbox(
            "去除完全重复行（默认关闭：仅新增 `is_duplicate` 标记列，不删除记录）",
            value=False,
        )
        if st.button("执行站内数据清洗", key="btn_run_cleaning", type="primary"):
            origin_for_clean = (
                "user_uploaded" if source_mode == "上传本地 CSV 文件" else "public_database"
            )
            cleaned_df, clean_report = clean_drug_data(
                df,
                default_data_origin=origin_for_clean,
                drop_exact_duplicates=drop_dups,
            )
            st.session_state["latest_cleaning_result"] = (cleaned_df, clean_report)

        if "latest_cleaning_result" in st.session_state:
            cleaned_df, clean_report = st.session_state["latest_cleaning_result"]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("清洗前 / 后行数", f"{clean_report['rows_before']} / {clean_report['rows_after']}")
            c2.metric("文本规范修正数", clean_report["text_cells_modified"])
            c3.metric("多值分隔符修正数", clean_report["multi_value_cells_modified"])
            c4.metric(
                "重复行（发现 / 删除）",
                f"{clean_report['duplicate_rows_found']} / {clean_report['duplicates_removed']}",
            )

            if clean_report["renamed_columns"]:
                st.info(f"已标准化的列名映射：{clean_report['renamed_columns']}")
            if clean_report["invalid_numeric_cells"]:
                st.warning(f"以下数值列存在无法解析为数字的单元格（已标记为缺失值）：{clean_report['invalid_numeric_cells']}")

            st.dataframe(cleaned_df, width="stretch", hide_index=True)
            cleaned_csv_bytes = cleaned_df.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="📥 导出清洗后数据为 CSV",
                data=cleaned_csv_bytes,
                file_name="pharmadata_cleaned_drugs.csv",
                mime="text/csv",
            )

    with tab_db:
        st.subheader("🗄️ 本地 SQLite 药库管理（database/pharma.db）")
        st.caption(
            "输入英文通用名后，系统会自动调用 PubChem 接口查询分子式、分子量、SMILES、XLogP、TPSA 等理化性质并持久保存到本地数据库。"
        )

        notice = st.session_state.pop("db_action_notice", None)
        if notice:
            st.success(notice)

        with st.form("add_drug_to_sqlite_form", clear_on_submit=True):
            st.markdown("**➕ 新增或更新药物记录（自动补齐 PubChem 理化性质）**")
            f1, f2 = st.columns(2)
            with f1:
                input_en = st.text_input("英文通用名（必填）*", placeholder="例如：caffeine / morphine / penicillin g")
                input_zh = st.text_input("中文通用名（选填）", placeholder="例如：咖啡因")
                input_class = st.text_input("药理分类（选填）", placeholder="例如：CNS stimulant")
            with f2:
                input_forms = st.text_input("示例剂型（选填，多值用分号分隔）", placeholder="例如：tablet; injection")
                input_route = st.text_input("给药途径（选填，多值用分号分隔）", placeholder="例如：oral")
                input_indication = st.text_input("适应症摘要（选填）", placeholder="例如：Apnea of prematurity; alertness")
            input_safety = st.text_input("安全提示（选填）", placeholder="例如：注意剂量上限及心血管影响")

            submitted = st.form_submit_button("🔍 查询 PubChem 并存入 SQLite 药库", type="primary")
            if submitted:
                if not input_en.strip():
                    st.error("请先填写英文通用名（generic_name_en）。")
                else:
                    with st.spinner(f"正在从 PubChem 查询 `{input_en.strip()}` 并写入数据库..."):
                        try:
                            saved_record, action = fetch_and_save_drug_from_pubchem(
                                generic_name_en=input_en,
                                generic_name_zh=input_zh,
                                pharmacological_class=input_class,
                                example_dosage_forms=input_forms,
                                route=input_route,
                                label_indication_summary=input_indication,
                                safety_note_for_database=input_safety,
                                db_path=DEFAULT_DB_PATH,
                            )
                            action_cn = "新增入库" if action == "inserted" else "已更新原有记录"
                            status = saved_record.get("pubchem_status", "unknown")
                            mw_text = saved_record.get("molecular_weight") or "未查到"
                            formula_text = saved_record.get("molecular_formula") or "未查到"
                            st.session_state["db_action_notice"] = (
                                f"✅ `{saved_record['generic_name_en']}` {action_cn}！"
                                f"PubChem 匹配状态：`{status}` ｜ 分子式：`{formula_text}` ｜ 分子量：`{mw_text}`"
                            )
                            st.rerun()
                        except Exception as exc:
                            st.error(f"写入 SQLite 失败：{exc}")

        st.divider()
        st.markdown("**🗑️ 删除本地数据库中的单条记录**")
        db_current_df = load_drugs_from_db(DEFAULT_DB_PATH)
        if db_current_df.empty:
            st.info("当前 SQLite 数据库为空。")
        else:
            del_options = list(db_current_df["generic_name_en"])
            zh_lookup = dict(zip(db_current_df["generic_name_en"], db_current_df["generic_name_zh"].fillna("")))

            def _fmt_del(en: str) -> str:
                zh = zh_lookup.get(en, "")
                return f"{zh} ({en})" if zh else en

            target_delete = st.selectbox(
                "选择要从 SQLite 删除的药物（不会影响 data/raw/ 原始 CSV）",
                options=del_options,
                format_func=_fmt_del,
                key="select_delete_drug",
            )
            if st.button("删除选中药物记录", key="btn_delete_drug"):
                if delete_drug_by_name(target_delete, db_path=DEFAULT_DB_PATH):
                    st.session_state["db_action_notice"] = f"🗑️ 已从 SQLite 药库删除 `{target_delete}`。"
                    st.rerun()


if __name__ == "__main__":
    main()
