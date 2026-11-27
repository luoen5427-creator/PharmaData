"""src.data_import 模块基础单元测试。

运行方式：
    python -m unittest discover -s tests -v
"""

from io import BytesIO
from pathlib import Path
import sys
import unittest

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_import import (  # noqa: E402
    CORE_DRUG_COLUMNS,
    DEFAULT_RAW_DATA_PATH,
    count_semicolon_values,
    load_drug_data,
    split_semicolon_values,
    summarize_dataset,
)


class TestDataImport(unittest.TestCase):
    """验证药物数据导入与基础摘要函数。"""

    def test_load_default_starter_csv(self) -> None:
        df = load_drug_data(DEFAULT_RAW_DATA_PATH, required_columns=CORE_DRUG_COLUMNS)
        self.assertEqual(len(df), 20)
        self.assertIn("data_origin", df.columns)
        self.assertEqual(df["data_origin"].iloc[0], "public_database")

    def test_missing_file_raises_error(self) -> None:
        with self.assertRaises(FileNotFoundError):
            load_drug_data(PROJECT_ROOT / "data" / "raw" / "not_exists.csv")

    def test_missing_required_columns_raises_error(self) -> None:
        csv_buffer = BytesIO("generic_name_en,generic_name_zh\naspirin,阿司匹林\n".encode("utf-8"))
        csv_buffer.name = "sample.csv"
        with self.assertRaises(ValueError):
            load_drug_data(csv_buffer, required_columns=CORE_DRUG_COLUMNS)

    def test_split_and_count_semicolon_values(self) -> None:
        series = pd.Series(["oral", "oral; intravenous", "inhalation", None])
        self.assertEqual(split_semicolon_values(series), ["inhalation", "intravenous", "oral"])
        counts_df = count_semicolon_values(series)
        oral_count = counts_df.loc[counts_df["项目"] == "oral", "药物数量"].iloc[0]
        self.assertEqual(int(oral_count), 2)

    def test_summarize_dataset(self) -> None:
        sample_df = pd.DataFrame(
            [
                {"name": "aspirin", "route": "oral"},
                {"name": "aspirin", "route": "oral"},
                {"name": "insulin", "route": None},
            ]
        )
        summary = summarize_dataset(sample_df)
        self.assertEqual(summary["row_count"], 3)
        self.assertEqual(summary["column_count"], 2)
        self.assertEqual(summary["total_missing"], 1)
        self.assertEqual(summary["duplicate_rows"], 1)


if __name__ == "__main__":
    unittest.main()
