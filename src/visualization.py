"""药学数据可视化模块（V1.0，基于 Matplotlib）。

提供面向药学基础信息分析的高清图表绘制与 PNG 导出功能：
1. 分子量 vs XLogP 散点图（带 Lipinski 参考阈值线）
2. 分子量区间分布柱状图
3. Lipinski 类药五规则初筛统计柱状图
"""

from io import BytesIO
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.drug_analysis import (  # noqa: E402
    build_molecular_weight_bins,
    evaluate_lipinski_rule,
)


def configure_chinese_font() -> None:
    """配置 Windows 常见中文字体与负号显示，避免图表中文或负号出现方块乱码。"""
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def figure_to_png_bytes(fig: Figure, dpi: int = 150) -> bytes:
    """将 Matplotlib Figure 导出为 PNG 字节流，供 Streamlit 下载按钮使用。"""
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=dpi, bbox_inches="tight")
    buffer.seek(0)
    return buffer.getvalue()


def plot_mw_vs_xlogp_scatter(
    df: pd.DataFrame,
    max_mw: float | None = None,
    annotate: bool = True,
) -> Figure:
    """绘制「分子量 vs XLogP」散点图，并叠加 Lipinski 五规则参考阈值线。

    参数:
        df: 包含 molecular_weight 和 xlogp 列的 DataFrame。
        max_mw: 可选上限（如 1000.0），用于聚焦小分子视图，并在标题注明未显示的记录数。
        annotate: 是否在散点旁标注药物名称。
    """
    required = ("molecular_weight", "xlogp")
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"缺少绘制散点图所需的列：{', '.join(missing)}")

    plot_df = df.copy()
    plot_df["molecular_weight"] = pd.to_numeric(plot_df["molecular_weight"], errors="coerce")
    plot_df["xlogp"] = pd.to_numeric(plot_df["xlogp"], errors="coerce")
    plot_df = plot_df.dropna(subset=["molecular_weight", "xlogp"])

    excluded_count = 0
    if max_mw is not None:
        excluded_count = int((plot_df["molecular_weight"] > max_mw).sum())
        plot_df = plot_df[plot_df["molecular_weight"] <= max_mw]

    if plot_df.empty:
        raise ValueError("当前条件下没有可用于绘制散点图的有效理化数据。")

    configure_chinese_font()
    fig, ax = plt.subplots(figsize=(8.5, 5.2))

    # 区分是否在 Lipinski 经典双指标阈值内（MW <= 500 且 XLogP <= 5）
    within_ro5 = (plot_df["molecular_weight"] <= 500) & (plot_df["xlogp"] <= 5)
    in_df = plot_df[within_ro5]
    out_df = plot_df[~within_ro5]

    if not in_df.empty:
        ax.scatter(
            in_df["molecular_weight"],
            in_df["xlogp"],
            color="#2E86AB",
            s=65,
            alpha=0.85,
            label=f"MW ≤ 500 且 XLogP ≤ 5（{len(in_df)} 种）",
            zorder=3,
        )
    if not out_df.empty:
        ax.scatter(
            out_df["molecular_weight"],
            out_df["xlogp"],
            color="#E07A5F",
            s=70,
            marker="D",
            alpha=0.88,
            label=f"超出 MW 或 XLogP 阈值（{len(out_df)} 种）",
            zorder=3,
        )

    # 绘制 Lipinski 阈值虚线
    ax.axvline(500, color="#C0392B", linestyle="--", linewidth=1.2, alpha=0.8, label="MW = 500 阈值")
    ax.axhline(5, color="#8E44AD", linestyle="--", linewidth=1.2, alpha=0.8, label="XLogP = 5 阈值")

    # 高亮理想口服小分子象限（左下方区域）
    x_min, x_max = ax.get_xlim()
    y_min, y_max = ax.get_ylim()
    ax.fill_betweenx(
        [y_min, min(5.0, y_max)],
        x_min,
        min(500.0, x_max),
        color="#D4EFDF",
        alpha=0.25,
        zorder=1,
    )
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)

    # 可选：为每个点添加药物名称标签
    if annotate:
        for _, row in plot_df.iterrows():
            label_text = str(row.get("generic_name_zh") or row.get("generic_name_en") or "").strip()
            if label_text:
                ax.annotate(
                    label_text,
                    (row["molecular_weight"], row["xlogp"]),
                    xytext=(5, 4),
                    textcoords="offset points",
                    fontsize=8.5,
                    color="#2C3E50",
                )

    title = "药物理化空间分布：分子量 vs XLogP"
    if excluded_count > 0 and max_mw is not None:
        title += f"（聚焦 MW ≤ {int(max_mw)}，未展示 {excluded_count} 条大分子记录）"

    ax.set_title(title, fontsize=12.5, fontweight="bold", pad=12)
    ax.set_xlabel("分子量 Molecular Weight (g/mol)", fontsize=10.5)
    ax.set_ylabel("脂水分配系数 XLogP", fontsize=10.5)
    ax.grid(True, linestyle=":", alpha=0.5, zorder=0)
    ax.legend(loc="best", fontsize=8.8, frameon=True)
    fig.tight_layout()
    return fig


def plot_mw_distribution_bar(df: pd.DataFrame) -> Figure:
    """绘制分子量区间分布柱状图（柱顶标注具体药物数量）。"""
    bins_df = build_molecular_weight_bins(df)
    if bins_df.empty:
        raise ValueError("缺少有效的 molecular_weight 数据，无法绘制分子量分布图。")

    configure_chinese_font()
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    bars = ax.bar(bins_df["分子量区间"], bins_df["药物数量"], color="#3B82F6", width=0.55, zorder=3)

    for bar in bars:
        height = int(bar.get_height())
        ax.annotate(
            f"{height}",
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )

    ax.set_title("药物分子量区间分布", fontsize=12, fontweight="bold", pad=10)
    ax.set_xlabel("分子量区间 (g/mol)", fontsize=10)
    ax.set_ylabel("药物数量", fontsize=10)
    ax.set_ylim(0, max(int(bins_df["药物数量"].max()) + 2, 3))
    ax.grid(axis="y", linestyle=":", alpha=0.5, zorder=0)
    plt.setp(ax.get_xticklabels(), rotation=15, ha="right")
    fig.tight_layout()
    return fig


def plot_lipinski_summary_bar(df: pd.DataFrame) -> Figure:
    """绘制 Lipinski 类药五规则初筛结果柱状图。"""
    lipinski_df = evaluate_lipinski_rule(df)
    if lipinski_df.empty:
        raise ValueError("缺少 Lipinski 评估所需的理化字段，无法绘制统计图。")

    counts = lipinski_df["Lipinski 评估"].value_counts()
    labels = list(counts.index)
    values = [int(v) for v in counts.values]

    color_map = {
        "符合（≤1 项违规）": "#27AE60",
        "超出阈值（≥2 项违规）": "#E67E22",
        "无法评估": "#95A5A6",
    }
    colors = [color_map.get(lbl, "#3B82F6") for lbl in labels]

    configure_chinese_font()
    fig, ax = plt.subplots(figsize=(6.8, 4.0))
    bars = ax.bar(labels, values, color=colors, width=0.45, zorder=3)

    for bar in bars:
        height = int(bar.get_height())
        ax.annotate(
            f"{height} 种",
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )

    ax.set_title("Lipinski 类药五规则初筛统计", fontsize=12, fontweight="bold", pad=10)
    ax.set_ylabel("药物数量", fontsize=10)
    ax.set_ylim(0, max(values) + 3)
    ax.grid(axis="y", linestyle=":", alpha=0.5, zorder=0)
    fig.tight_layout()
    return fig
