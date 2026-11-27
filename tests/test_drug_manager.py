"""src.drug_manager 模块单元测试。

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

from src.drug_manager import filter_drugs, get_numeric_bounds, get_slider_bounds  # noqa: E402


class TestDrugManager(unittest.TestCase):
    """验证多条件查询筛选与数值边界提取。"""

    def setUp(self) -> None:
        self.sample_df = pd.DataFrame(
            [
                {
                    "generic_name_en": "aspirin",
                    "generic_name_zh": "阿司匹林",
                    "pharmacological_class": "NSAID",
                    "route": "oral",
                    "label_indication_summary": "Pain; fever",
                    "molecular_weight": 180.16,
                    "xlogp": 1.2,
                },
                {
                    "generic_name_en": "furosemide",
                    "generic_name_zh": "呋塞米",
                    "pharmacological_class": "loop diuretic",
                    "route": "oral; intravenous",
                    "label_indication_summary": "Edema; hypertension",
                    "molecular_weight": 330.74,
                    "xlogp": 2.0,
                },
                {
                    "generic_name_en": "insulin glargine",
                    "generic_name_zh": "甘精胰岛素",
                    "pharmacological_class": "long-acting insulin analogue",
                    "route": "subcutaneous",
                    "label_indication_summary": "Diabetes mellitus",
                    "molecular_weight": 6063.0,
                    "xlogp": -14.1,
                },
            ]
        )

    def test_keyword_filter(self) -> None:
        result = filter_drugs(self.sample_df, keyword="NSAID")
        self.assertEqual(len(result), 1)
        self.assertEqual(result.loc[0, "generic_name_en"], "aspirin")

    def test_route_filter_handles_semicolon_values(self) -> None:
        result = filter_drugs(self.sample_df, selected_routes=["intravenous"])
        self.assertEqual(len(result), 1)
        self.assertEqual(result.loc[0, "generic_name_en"], "furosemide")

    def test_numeric_range_filters(self) -> None:
        result = filter_drugs(
            self.sample_df,
            mw_range=(100.0, 500.0),
            xlogp_range=(1.5, 5.0),
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result.loc[0, "generic_name_en"], "furosemide")

    def test_get_numeric_bounds(self) -> None:
        bounds = get_numeric_bounds(self.sample_df, "molecular_weight")
        self.assertEqual(bounds, (180.16, 6063.0))
        self.assertIsNone(get_numeric_bounds(self.sample_df, "missing_col"))

    def test_get_slider_bounds_covers_decimal_extremes(self) -> None:
        df = pd.DataFrame([{"molecular_weight": 129.156}, {"molecular_weight": 500.124}])
        low, high = get_slider_bounds(df, "molecular_weight", decimals=2)
        self.assertEqual((low, high), (129.15, 500.13))
        self.assertLessEqual(low, 129.156)
        self.assertGreaterEqual(high, 500.124)


if __name__ == "__main__":
    unittest.main()
