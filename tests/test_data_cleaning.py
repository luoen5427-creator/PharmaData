"""src.data_cleaning 模块单元测试。

运行方式：
    python -m unittest discover -s tests -v
"""

from pathlib import Path
import sys
import unittest

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_cleaning import clean_drug_data, standardize_column_names  # noqa: E402


class TestDataCleaning(unittest.TestCase):
    """验证字段标准化、多值分隔符清洗、数值容错与重复行标记/去重。"""

    def test_standardize_column_names_maps_aliases(self) -> None:
        df = pd.DataFrame([{"英文名": "Aspirin", " 中文名 ": "阿司匹林", "分子量": "180.16"}])
        standardized, renamed = standardize_column_names(df)
        self.assertIn("generic_name_en", standardized.columns)
        self.assertIn("generic_name_zh", standardized.columns)
        self.assertIn("molecular_weight", standardized.columns)
        self.assertEqual(renamed["英文名"], "generic_name_en")

    def test_clean_drug_data_normalizes_text_semicolons_and_numbers(self) -> None:
        raw_df = pd.DataFrame(
            [
                {
                    "英文名": "  Aspirin  ",
                    "中文名": " 阿司匹林 ",
                    "给药途径": "Oral； oral、 Intravenous ",
                    "分子量": "180.16",
                },
                {
                    "英文名": "Ibuprofen",
                    "中文名": "   ",
                    "给药途径": "oral",
                    "分子量": "not_a_number",
                },
            ]
        )

        cleaned, report = clean_drug_data(raw_df, default_data_origin="user_uploaded")

        # 确认原始 DataFrame 未被原地修改
        self.assertIn("英文名", raw_df.columns)
        self.assertEqual(cleaned.loc[0, "generic_name_en"], "aspirin")
        self.assertEqual(cleaned.loc[0, "route"], "oral; intravenous")
        self.assertTrue(pd.isna(cleaned.loc[1, "generic_name_zh"]))
        self.assertAlmostEqual(float(cleaned.loc[0, "molecular_weight"]), 180.16)
        self.assertTrue(pd.isna(cleaned.loc[1, "molecular_weight"]))
        self.assertEqual(report["invalid_numeric_cells"]["molecular_weight"], 1)
        self.assertEqual(cleaned.loc[0, "data_origin"], "user_uploaded")

    def test_duplicate_marking_vs_dropping(self) -> None:
        df = pd.DataFrame(
            [
                {"generic_name_en": "aspirin", "route": "oral"},
                {"generic_name_en": " Aspirin ", "route": "Oral"},
            ]
        )

        marked_df, marked_report = clean_drug_data(df, drop_exact_duplicates=False)
        self.assertEqual(len(marked_df), 2)
        self.assertEqual(marked_report["duplicate_rows_found"], 1)
        self.assertEqual(marked_report["duplicates_removed"], 0)
        self.assertFalse(bool(marked_df.loc[0, "is_duplicate"]))
        self.assertTrue(bool(marked_df.loc[1, "is_duplicate"]))

        dedup_df, dedup_report = clean_drug_data(df, drop_exact_duplicates=True)
        self.assertEqual(len(dedup_df), 1)
        self.assertEqual(dedup_report["duplicates_removed"], 1)


if __name__ == "__main__":
    unittest.main()
