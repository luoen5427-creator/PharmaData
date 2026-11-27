"""药物基础信息字段规范化与数据清洗模块（V1.0）。

遵循 PharmaData 药学数据规范：
1. 所有清洗操作均基于副本执行，绝不修改 data/raw/ 下的原始文件。
2. 不随意删除缺失值或药学上的大分子“极端值”，改为显式统计与标记。
3. 每次清洗均返回结构化清洗报告（cleaning_report），确保变更过程可追溯。
"""

from pathlib import Path
import re
import sys
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_import import load_drug_data  # noqa: E402
from src.pubchem_client import DEFAULT_ENRICHED_DATA_PATH  # noqa: E402

DEFAULT_CLEANED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "drugs_cleaned.csv"

# 常见中英文外部表格列名 -> 项目标准 snake_case 列名映射
COLUMN_ALIAS_MAP: dict[str, str] = {
    "generic_name": "generic_name_en",
    "drug_name": "generic_name_en",
    "英文名": "generic_name_en",
    "英文通用名": "generic_name_en",
    "中文名": "generic_name_zh",
    "中文通用名": "generic_name_zh",
    "药理分类": "pharmacological_class",
    "剂型": "example_dosage_forms",
    "给药途径": "route",
    "适应症": "label_indication_summary",
    "分子量": "molecular_weight",
    "分子式": "molecular_formula",
}

# 需要统一为英文小写的列
LOWERCASE_COLUMNS: tuple[str, ...] = (
    "generic_name_en",
    "route",
    "example_dosage_forms",
)

# 以分号分隔的多值标签列
MULTI_VALUE_COLUMNS: tuple[str, ...] = (
    "pharmacological_class",
    "example_dosage_forms",
    "route",
)

# 数值型理化指标列
NUMERIC_COLUMNS: tuple[str, ...] = (
    "molecular_weight",
    "xlogp",
    "tpsa",
    "h_bond_donor_count",
    "h_bond_acceptor_count",
)

# 允许的 data_origin 枚举值
VALID_DATA_ORIGINS: set[str] = {
    "public_database",
    "experimental",
    "simulated",
    "predicted",
    "user_uploaded",
}


def standardize_column_names(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """清理列名空格并将常见别名映射为项目标准 snake_case 字段名。"""
    result = df.copy()
    renamed_map: dict[str, str] = {}
    new_columns: list[str] = []

    for col in result.columns:
        raw_name = str(col).strip()
        # 若命中别名表且目标列尚未存在，则映射为标准名
        mapped = COLUMN_ALIAS_MAP.get(raw_name, COLUMN_ALIAS_MAP.get(raw_name.lower(), raw_name))
        if mapped != raw_name and mapped not in new_columns and mapped not in result.columns:
            renamed_map[raw_name] = mapped
            new_columns.append(mapped)
        else:
            new_columns.append(raw_name)

    result.columns = new_columns
    return result, renamed_map


def _clean_single_text(value: Any) -> Any:
    """清理单个文本单元格：去首尾空格、合并连续空白，空串转为 pd.NA。"""
    if pd.isna(value):
        return pd.NA
    text = re.sub(r"\s+", " ", str(value).strip())
    return text if text else pd.NA


def _normalize_semicolon_text(value: Any, to_lower: bool = False) -> Any:
    """将中文分号 '；' 或顿号 '、' 统一为英文 '; '，并去除同一单元格内的重复标签。"""
    if pd.isna(value):
        return pd.NA

    parts = re.split(r"[;；、]+", str(value))
    cleaned_items: list[str] = []
    seen: set[str] = set()

    for part in parts:
        item = re.sub(r"\s+", " ", part.strip())
        if to_lower:
            item = item.lower()
        if item and item not in seen:
            seen.add(item)
            cleaned_items.append(item)

    return "; ".join(cleaned_items) if cleaned_items else pd.NA


def clean_drug_data(
    df: pd.DataFrame,
    default_data_origin: str = "public_database",
    drop_exact_duplicates: bool = False,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """执行非破坏性药物数据清洗，返回 (清洗后 DataFrame, 结构化清洗报告)。

    参数:
        df: 原始输入 DataFrame（不会被原地修改）。
        default_data_origin: 缺失 data_origin 时补充的来源标识。
        drop_exact_duplicates: 是否删除完全重复行；默认 False（仅新增 is_duplicate 标记列）。
    """
    if df.empty:
        raise ValueError("输入数据表为空，无法执行清洗。")

    rows_before = int(len(df))
    cleaned, renamed_columns = standardize_column_names(df)

    # 1. 清洗所有文本列的多余空格与空字符串
    text_cells_modified = 0
    for col in cleaned.columns:
        if pd.api.types.is_object_dtype(cleaned[col]) or pd.api.types.is_string_dtype(cleaned[col]):
            before_series = cleaned[col].astype("string")
            cleaned[col] = cleaned[col].apply(_clean_single_text)
            after_series = cleaned[col].astype("string")
            text_cells_modified += int((before_series.fillna("") != after_series.fillna("")).sum())

    # 2. 统一关键列的英文小写
    for col in LOWERCASE_COLUMNS:
        if col in cleaned.columns:
            cleaned[col] = cleaned[col].apply(lambda v: pd.NA if pd.isna(v) else str(v).lower())

    # 3. 规范分号分隔的多值列
    multi_value_cells_modified = 0
    for col in MULTI_VALUE_COLUMNS:
        if col in cleaned.columns:
            before_series = cleaned[col].astype("string")
            to_lower = col in LOWERCASE_COLUMNS
            cleaned[col] = cleaned[col].apply(lambda v: _normalize_semicolon_text(v, to_lower=to_lower))
            after_series = cleaned[col].astype("string")
            multi_value_cells_modified += int((before_series.fillna("") != after_series.fillna("")).sum())

    # 4. 数值列安全转换，记录无法解析为数字的单元格数（不删行）
    invalid_numeric_cells: dict[str, int] = {}
    for col in NUMERIC_COLUMNS:
        if col in cleaned.columns:
            non_null_before = int(cleaned[col].notna().sum())
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")
            non_null_after = int(cleaned[col].notna().sum())
            failed_count = non_null_before - non_null_after
            if failed_count > 0:
                invalid_numeric_cells[col] = failed_count

    # 5. 确保 data_origin 存在且取值规范
    safe_origin = default_data_origin if default_data_origin in VALID_DATA_ORIGINS else "user_uploaded"
    if "data_origin" not in cleaned.columns:
        cleaned["data_origin"] = safe_origin
    else:
        cleaned["data_origin"] = cleaned["data_origin"].fillna(safe_origin)

    # 6. 标记或按需去除完全重复行
    duplicate_mask = cleaned.duplicated(keep="first")
    duplicate_count = int(duplicate_mask.sum())

    if drop_exact_duplicates:
        cleaned = cleaned.loc[~duplicate_mask].reset_index(drop=True)
        duplicates_removed = duplicate_count
    else:
        cleaned["is_duplicate"] = duplicate_mask
        duplicates_removed = 0

    missing_by_column = {str(col): int(cnt) for col, cnt in cleaned.isna().sum().items()}
    report: dict[str, Any] = {
        "rows_before": rows_before,
        "rows_after": int(len(cleaned)),
        "renamed_columns": renamed_columns,
        "text_cells_modified": text_cells_modified,
        "multi_value_cells_modified": multi_value_cells_modified,
        "invalid_numeric_cells": invalid_numeric_cells,
        "duplicate_rows_found": duplicate_count,
        "duplicates_removed": duplicates_removed,
        "missing_by_column": missing_by_column,
        "total_missing": int(sum(missing_by_column.values())),
    }
    return cleaned, report


def clean_and_save_dataset(
    input_path: Path = DEFAULT_ENRICHED_DATA_PATH,
    output_path: Path = DEFAULT_CLEANED_DATA_PATH,
    drop_exact_duplicates: bool = False,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """读取数据表，执行清洗并保存到 data/processed/ 目录。"""
    raw_df = load_drug_data(input_path, default_data_origin="public_database")
    cleaned_df, report = clean_drug_data(
        raw_df,
        default_data_origin="public_database",
        drop_exact_duplicates=drop_exact_duplicates,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(output_path, index=False, encoding="utf-8-sig")
    return cleaned_df, report


if __name__ == "__main__":
    _, summary = clean_and_save_dataset()
    print("清洗完成！报告摘要：")
    for key, value in summary.items():
        if key != "missing_by_column":
            print(f"  - {key}: {value}")
    print(f"清洗后文件已保存至：{DEFAULT_CLEANED_DATA_PATH}")
