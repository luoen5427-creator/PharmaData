"""src.visualization 模块单元测试。

运行方式：
    python -m unittest discover -s tests -v
"""

from pathlib import Path
import sys
import unittest

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import pandas as pd

matplotlib.use("Agg")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.visualization import (  # noqa: E402
    figure_to_png_bytes,
    plot_lipinski_summary_bar,
    plot_mw_distribution_bar,
    plot_mw_vs_xlogp_scatter,
)


class TestVisualization(unittest.TestCase):
    """验证药学图表生成与 PNG 字节导出。"""

    def setUp(self) -> None:
        self.sample_df = pd.DataFrame(
            [
                {
                    "generic_name_zh": "阿司匹林",
                    "generic_name_en": "aspirin",
                    "molecular_weight": 180.16,
                    "xlogp": 1.2,
                    "h_bond_donor_count": 1,
                    "h_bond_acceptor_count": 4,
                },
                {
                    "generic_name_zh": "阿奇霉素",
                    "generic_name_en": "azithromycin",
                    "molecular_weight": 749.0,
                    "xlogp": 4.0,
                    "h_bond_donor_count": 5,
                    "h_bond_acceptor_count": 14,
                },
                {
                    "generic_name_zh": "甘精胰岛素",
                    "generic_name_en": "insulin glargine",
                    "molecular_weight": 6063.0,
                    "xlogp": -14.1,
                    "h_bond_donor_count": 88,
                    "h_bond_acceptor_count": 90,
                },
            ]
        )

    def test_scatter_plot_and_png_export(self) -> None:
        fig = plot_mw_vs_xlogp_scatter(self.sample_df, max_mw=1000.0, annotate=True)
        try:
            self.assertIsInstance(fig, Figure)
            self.assertIn("未展示 1 条大分子记录", fig.axes[0].get_title())
            png_bytes = figure_to_png_bytes(fig)
            self.assertTrue(png_bytes.startswith(b"\x89PNG"))
        finally:
            plt.close(fig)

    def test_scatter_missing_columns_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            plot_mw_vs_xlogp_scatter(pd.DataFrame([{"generic_name_en": "aspirin"}]))

    def test_mw_distribution_and_lipinski_bars(self) -> None:
        fig_mw = plot_mw_distribution_bar(self.sample_df)
        fig_ro5 = plot_lipinski_summary_bar(self.sample_df)
        try:
            self.assertTrue(figure_to_png_bytes(fig_mw).startswith(b"\x89PNG"))
            self.assertTrue(figure_to_png_bytes(fig_ro5).startswith(b"\x89PNG"))
        finally:
            plt.close(fig_mw)
            plt.close(fig_ro5)


if __name__ == "__main__":
    unittest.main()
