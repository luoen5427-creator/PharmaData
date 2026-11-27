"""药物基础统计与理化性质分析模块（V1.0）。

提供可复用的统计计算函数，与 Streamlit 展示层解耦：
1. 理化指标汇总统计（均值、中位数、最值等）
2. 分子量区间分布统计
3. Lipinski 类药五规则（Rule of 5）初筛评估
"""

import pandas as pd

# 理化数值指标：(列名, 中文展示名称)
PHYSICOCHEMICAL_SPECS: tuple[tuple[str, str], ...] = (
    ("molecular_weight", "分子量 (g/mol)"),
    ("xlogp", "脂水分配系数 (XLogP)"),
    ("tpsa", "极性表面积 TPSA (Å²)"),
    ("h_bond_donor_count", "氢键供体数 (HBD)"),
    ("h_bond_acceptor_count", "氢键受体数 (HBA)"),
)

LIPINSKI_REQUIRED_COLUMNS: tuple[str, ...] = (
    "molecular_weight",
    "xlogp",
    "h_bond_donor_count",
    "h_bond_acceptor_count",
)


def has_physicochemical_columns(df: pd.DataFrame) -> bool:
    """判断数据表是否已包含基础理化性质列。"""
    return "molecular_weight" in df.columns


def summarize_physicochemical_properties(df: pd.DataFrame) -> pd.DataFrame:
    """汇总各数值型理化指标的样本数、均值、中位数及最值。"""
    rows: list[dict[str, object]] = []

    for col, label in PHYSICOCHEMICAL_SPECS:
        if col not in df.columns:
            continue
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        if series.empty:
            continue

        rows.append(
            {
                "理化指标": label,
                "有效记录数": int(series.count()),
                "平均值": round(float(series.mean()), 2),
                "中位数": round(float(series.median()), 2),
                "最小值": round(float(series.min()), 2),
                "最大值": round(float(series.max()), 2),
            }
        )

    return pd.DataFrame(rows)


def build_molecular_weight_bins(df: pd.DataFrame) -> pd.DataFrame:
    """按药学常见分子量区间分组统计药物数量（兼顾小分子与大分子生物药）。"""
    if "molecular_weight" not in df.columns:
        return pd.DataFrame(columns=["分子量区间", "药物数量"])

    mw_series = pd.to_numeric(df["molecular_weight"], errors="coerce").dropna()
    if mw_series.empty:
        return pd.DataFrame(columns=["分子量区间", "药物数量"])

    bins = [0, 200, 350, 500, 1000, float("inf")]
    labels = ["< 200", "200 - 350", "350 - 500", "500 - 1000", "> 1000（大分子/多肽）"]

    categorized = pd.cut(mw_series, bins=bins, labels=labels, right=True)
    counts = categorized.value_counts().reindex(labels, fill_value=0)

    return pd.DataFrame(
        [{"分子量区间": str(label), "药物数量": int(count)} for label, count in counts.items()]
    )


def evaluate_lipinski_rule(df: pd.DataFrame) -> pd.DataFrame:
    """按 Lipinski 类药五规则评估每条药物记录的违规项数（通常允许 ≤ 1 项违规）。

    标准阈值：
    - 分子量 <= 500
    - XLogP <= 5
    - 氢键供体数 <= 5
    - 氢键受体数 <= 10
    """
    missing_cols = [col for col in LIPINSKI_REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        return pd.DataFrame()

    results: list[dict[str, object]] = []
    for _, row in df.iterrows():
        mw = pd.to_numeric(row.get("molecular_weight"), errors="coerce")
        xlogp = pd.to_numeric(row.get("xlogp"), errors="coerce")
        hbd = pd.to_numeric(row.get("h_bond_donor_count"), errors="coerce")
        hba = pd.to_numeric(row.get("h_bond_acceptor_count"), errors="coerce")

        # 任一关键参数缺失时，不强行打分，标记为数据不全
        if pd.isna(mw) or pd.isna(xlogp) or pd.isna(hbd) or pd.isna(hba):
            violations_text = "数据不全"
            status_text = "无法评估"
        else:
            violations = 0
            if mw > 500:
                violations += 1
            if xlogp > 5:
                violations += 1
            if hbd > 5:
                violations += 1
            if hba > 10:
                violations += 1

            violations_text = str(violations)
            status_text = "符合（≤1 项违规）" if violations <= 1 else "超出阈值（≥2 项违规）"

        results.append(
            {
                "中文名": row.get("generic_name_zh", ""),
                "英文名": row.get("generic_name_en", ""),
                "分子量": None if pd.isna(mw) else round(float(mw), 2),
                "XLogP": None if pd.isna(xlogp) else round(float(xlogp), 2),
                "HBD": None if pd.isna(hbd) else int(hbd),
                "HBA": None if pd.isna(hba) else int(hba),
                "违规项数": violations_text,
                "Lipinski 评估": status_text,
            }
        )

    return pd.DataFrame(results)
