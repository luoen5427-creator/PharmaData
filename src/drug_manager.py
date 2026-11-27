"""药物信息查询与多条件筛选模块（V1.0）。

将查询过滤逻辑与 Streamlit 界面层解耦，支持：
1. 中英文药名、药理分类、适应症关键词模糊匹配
2. 分号分隔给药途径（route）多选匹配
3. 分子量（molecular_weight）与 XLogP 数值区间筛选
"""

import math
from typing import Sequence

import pandas as pd

# 默认参与关键词模糊搜索的文本字段
DEFAULT_SEARCH_COLUMNS: tuple[str, ...] = (
    "generic_name_en",
    "generic_name_zh",
    "pharmacological_class",
    "label_indication_summary",
)


def get_numeric_bounds(df: pd.DataFrame, column: str) -> tuple[float, float] | None:
    """获取指定数值列的 (最小值, 最大值)；若列不存在或无有效数值则返回 None。"""
    if column not in df.columns:
        return None
    series = pd.to_numeric(df[column], errors="coerce").dropna()
    if series.empty:
        return None
    return float(series.min()), float(series.max())


def get_slider_bounds(
    df: pd.DataFrame,
    column: str,
    decimals: int = 2,
) -> tuple[float, float] | None:
    """获取用于界面滑块的 (下限, 上限)：下限向下取整、上限向上取整，确保完整包含所有极值。"""
    bounds = get_numeric_bounds(df, column)
    if bounds is None:
        return None
    low, high = bounds
    factor = 10**decimals
    return math.floor(low * factor) / factor, math.ceil(high * factor) / factor


def _apply_numeric_range(
    df: pd.DataFrame,
    column: str,
    value_range: tuple[float, float] | None,
) -> pd.DataFrame:
    """按闭区间 [low, high] 筛选指定数值列（列不存在或未指定区间时原样返回）。"""
    if value_range is None or column not in df.columns:
        return df

    low, high = value_range
    numeric_series = pd.to_numeric(df[column], errors="coerce")
    mask = (numeric_series >= low) & (numeric_series <= high)
    return df[mask]


def filter_drugs(
    df: pd.DataFrame,
    keyword: str = "",
    selected_routes: Sequence[str] | None = None,
    mw_range: tuple[float, float] | None = None,
    xlogp_range: tuple[float, float] | None = None,
) -> pd.DataFrame:
    """按多条件筛选药物记录（始终返回副本，不修改原始 DataFrame）。"""
    filtered = df.copy()

    # 1. 关键词模糊匹配
    clean_keyword = keyword.strip().lower()
    if clean_keyword:
        search_cols = [col for col in DEFAULT_SEARCH_COLUMNS if col in filtered.columns]
        if search_cols:
            mask = pd.Series(False, index=filtered.index)
            for col in search_cols:
                col_match = (
                    filtered[col]
                    .fillna("")
                    .astype(str)
                    .str.lower()
                    .str.contains(clean_keyword, regex=False)
                )
                mask = mask | col_match
            filtered = filtered[mask]

    # 2. 给药途径筛选（支持分号分隔多值，如 "oral; intravenous"）
    if selected_routes and "route" in filtered.columns:
        selected_set = {str(item).strip().lower() for item in selected_routes if str(item).strip()}

        def _row_matches_route(route_text: object) -> bool:
            if pd.isna(route_text):
                return False
            row_routes = {
                part.strip().lower() for part in str(route_text).split(";") if part.strip()
            }
            return bool(row_routes & selected_set)

        filtered = filtered[filtered["route"].apply(_row_matches_route)]

    # 3. 数值区间筛选（分子量、XLogP）
    filtered = _apply_numeric_range(filtered, "molecular_weight", mw_range)
    filtered = _apply_numeric_range(filtered, "xlogp", xlogp_range)

    return filtered.reset_index(drop=True)
