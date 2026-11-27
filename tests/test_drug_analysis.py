"""src.drug_analysis 模块单元测试。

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

from src.drug_analysis import (  # noqa: E402
    build_molecular_weight_bins,
    evaluate_lipinski_rule,
    has_physicochemical_columns,
    summarize_physicochemical_properties,
)


class TestDrugAnalysis(unittest.TestCase):
    """验证理化指标统计、分子量区间分组与 Lipinski 规则评估。"""

    def setUp(self) -> None:
        self.sample_df = pd.DataFrame(
            [
                {
                    "generic_name_zh": "阿司匹林",
                    "generic_name_en": "aspirin",
                    "molecular_weight": 180.16,
                    "xlogp": 1.2,
                    "tpsa": 63.6,
                    "h_bond_donor_count": 1,
                    "h_bond_acceptor_count": 4,
                },
                {
                    "generic_name_zh": "阿奇霉素",
                    "generic_name_en": "azithromycin",
                    "molecular_weight": 749.0,
                    "xlogp": 4.0,
                    "tpsa": 180.0,
                    "h_bond_donor_count": 5,
                    "h_bond_acceptor_count": 14,
                },
            ]
        )

    def test_has_physicochemical_columns(self) -> None:
        self.assertTrue(has_physicochemical_columns(self.sample_df))
        self.assertFalse(has_physicochemical_columns(pd.DataFrame([{"generic_name_en": "aspirin"}])))

    def test_summarize_physicochemical_properties(self) -> None:
        summary_df = summarize_physicochemical_properties(self.sample_df)
        self.assertEqual(len(summary_df), 5)
        mw_row = summary_df.loc[summary_df["理化指标"] == "分子量 (g/mol)"].iloc[0]
        self.assertEqual(int(mw_row["有效记录数"]), 2)
        self.assertAlmostEqual(float(mw_row["最小值"]), 180.16)
        self.assertAlmostEqual(float(mw_row["最大值"]), 749.0)

    def test_build_molecular_weight_bins(self) -> None:
        bins_df = build_molecular_weight_bins(self.sample_df)
        self.assertEqual(int(bins_df["药物数量"].sum()), 2)
        lt200 = bins_df.loc[bins_df["分子量区间"] == "< 200", "药物数量"].iloc[0]
        b500_1000 = bins_df.loc[bins_df["分子量区间"] == "500 - 1000", "药物数量"].iloc[0]
        self.assertEqual(int(lt200), 1)
        self.assertEqual(int(b500_1000), 1)

    def test_evaluate_lipinski_rule(self) -> None:
        lipinski_df = evaluate_lipinski_rule(self.sample_df)
        self.assertEqual(lipinski_df.loc[0, "违规项数"], "0")
        self.assertEqual(lipinski_df.loc[0, "Lipinski 评估"], "符合（≤1 项违规）")
        # 阿奇霉素 MW > 500 且 HBA > 10，共 2 项违规
        self.assertEqual(lipinski_df.loc[1, "违规项数"], "2")
        self.assertEqual(lipinski_df.loc[1, "Lipinski 评估"], "超出阈值（≥2 项违规）")


if __name__ == "__main__":
    unittest.main()
