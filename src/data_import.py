"""药物数据导入与基础质量摘要模块（V1.0）。

遵循 PharmaData 数据保护原则：
1. 本模块只负责读取数据，绝不修改或覆盖 data/raw/ 下的原始文件。
2. 所有导入的数据均标注 data_origin，避免将公开示例数据与实验或临床结论混淆。
"""

from pathlib import Path
from typing import Any

import pandas as pd

# 项目根目录：当前文件位于 PharmaData/src/data_import.py，向上两级即项目根目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "drug_information_starter.csv"

# V1.0 药物基础信息核心推荐字段（用于校验基础表格结构）
CORE_DRUG_COLUMNS = (
    "generic_name_en",
    "generic_name_zh",
    "pharmacological_class",
    "route",
)

# Windows 下常见的 CSV 文件编码尝试顺序
CSV_ENCODINGS = ("utf-8-sig", "utf-8", "gbk")


def _read_csv_with_fallback(source: Path | Any) -> pd.DataFrame:
    """按常见编码顺序尝试读取 CSV 文件，避免中文乱码或编码报错。"""
    last_error: Exception | None = None

    for encoding in CSV_ENCODINGS:
        try:
            # 如果是网页上传的文件对象（带 seek 方法），每次重试前需把指针拨回开头
            if hasattr(source, "seek"):
                source.seek(0)
            return pd.read_csv(source, encoding=encoding)
        except UnicodeDecodeError as exc:
            last_error = exc

    raise ValueError(f"无法识别 CSV 文件编码（已尝试 {CSV_ENCODINGS}）。") from last_error


def load_drug_data(
    source: Path | str | Any = DEFAULT_RAW_DATA_PATH,
    required_columns: tuple[str, ...] | list[str] | None = None,
    default_data_origin: str = "public_database",
) -> pd.DataFrame:
    """读取药物基础信息表（CSV），执行基础校验并返回新的 DataFrame。

    参数:
        source: 本地文件路径（str/Path）或文件流对象（如 Streamlit 上传文件）。
        required_columns: 可选，要求必须存在的列名列表；若缺少则抛出 ValueError。
        default_data_origin: 当数据缺少 data_origin 列时自动补充的来源标识。

    返回:
        包含标准化基础校验信息的 pandas.DataFrame。
    """
    if isinstance(source, (str, Path)):
        file_path = Path(source)
        if not file_path.exists():
            raise FileNotFoundError(f"找不到数据文件：{file_path}")
        if not file_path.is_file():
            raise ValueError(f"指定路径不是有效文件：{file_path}")

        suffix = file_path.suffix.lower()
        if suffix != ".csv":
            raise ValueError(f"V1.0 当前仅支持读取 .csv 文件，收到的是：{suffix}")
        df = _read_csv_with_fallback(file_path)
    else:
        file_name = getattr(source, "name", "")
        if file_name and not file_name.lower().endswith(".csv"):
            raise ValueError(f"V1.0 当前仅支持上传 .csv 文件，收到的是：{file_name}")
        df = _read_csv_with_fallback(source)

    if df.empty:
        raise ValueError("数据文件为空，没有可分析的药物记录。")

    # 统一清理列名首尾可能误带的多余空格
    df.columns = [str(col).strip() for col in df.columns]

    if required_columns:
        missing_cols = [col for col in required_columns if col not in df.columns]
        if missing_cols:
            raise ValueError(f"数据缺少必要字段：{', '.join(missing_cols)}")

    # 若原始表不含 data_origin，则补充来源属性，确保数据性质可追溯
    if "data_origin" not in df.columns:
        df = df.copy()
        df["data_origin"] = default_data_origin

    return df


def split_semicolon_values(series: pd.Series) -> list[str]:
    """拆分以分号 ';' 分隔的多值文本列（如剂型、给药途径），返回去重排序后的列表。"""
    unique_items: set[str] = set()
    for raw_value in series.dropna():
        parts = str(raw_value).split(";")
        for part in parts:
            cleaned = part.strip()
            if cleaned:
                unique_items.add(cleaned)
    return sorted(unique_items)


def count_semicolon_values(series: pd.Series) -> pd.DataFrame:
    """统计以分号 ';' 分隔的多值字段出现频次，返回按频次降序排列的 DataFrame。"""
    counts: dict[str, int] = {}
    for raw_value in series.dropna():
        parts = str(raw_value).split(";")
        # 同一条药物记录中若重复出现同一标签，只记一次，避免重复计数
        seen_in_row = {part.strip() for part in parts if part.strip()}
        for item in seen_in_row:
            counts[item] = counts.get(item, 0) + 1

    if not counts:
        return pd.DataFrame(columns=["项目", "药物数量"])

    result = pd.DataFrame(
        [{"项目": key, "药物数量": value} for key, value in counts.items()]
    )
    return result.sort_values(by=["药物数量", "项目"], ascending=[False, True]).reset_index(
        drop=True
    )


def summarize_dataset(df: pd.DataFrame) -> dict[str, Any]:
    """生成数据集基础质量摘要（行数、列数、各列缺失数、完全重复行数）。"""
    missing_counts = {str(col): int(count) for col, count in df.isna().sum().items()}
    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": [str(col) for col in df.columns],
        "missing_counts": missing_counts,
        "total_missing": int(sum(missing_counts.values())),
        "duplicate_rows": int(df.duplicated().sum()),
    }
