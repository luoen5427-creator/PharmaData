"""src.database_manager 模块单元测试（使用临时目录，不影响真实 database/pharma.db）。

运行方式：
    python -m unittest discover -s tests -v
"""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database_manager import (  # noqa: E402
    delete_drug_by_name,
    fetch_and_save_drug_from_pubchem,
    import_dataframe_to_db,
    init_database,
    load_drugs_from_db,
    upsert_drug_record,
)


class TestDatabaseManager(unittest.TestCase):
    """验证 SQLite 建表、UPSERT 去重更新、批量导入、删除与 PubChem 自动入库。"""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_pharma.db"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_upsert_and_load_roundtrip(self) -> None:
        init_database(self.db_path)
        action1 = upsert_drug_record(
            {
                "generic_name_en": "Aspirin",
                "generic_name_zh": "阿司匹林",
                "molecular_weight": 180.16,
            },
            db_path=self.db_path,
        )
        self.assertEqual(action1, "inserted")

        # 同名不同大小写应触发更新而非重复插入
        action2 = upsert_drug_record(
            {
                "generic_name_en": " aspirin ",
                "generic_name_zh": "阿司匹林",
                "pharmacological_class": "NSAID",
                "molecular_weight": 180.16,
            },
            db_path=self.db_path,
        )
        self.assertEqual(action2, "updated")

        df = load_drugs_from_db(self.db_path)
        self.assertEqual(len(df), 1)
        self.assertEqual(df.loc[0, "generic_name_en"], "aspirin")
        self.assertEqual(df.loc[0, "pharmacological_class"], "NSAID")

    def test_import_dataframe_and_delete(self) -> None:
        sample_df = pd.DataFrame(
            [
                {"generic_name_en": "ibuprofen", "generic_name_zh": "布洛芬"},
                {"generic_name_en": "metformin", "generic_name_zh": "二甲双胍"},
                {"generic_name_en": "   ", "generic_name_zh": "无效行"},
            ]
        )
        stats = import_dataframe_to_db(sample_df, db_path=self.db_path)
        self.assertEqual(stats, {"inserted": 2, "updated": 0, "skipped": 1})

        deleted = delete_drug_by_name("ibuprofen", db_path=self.db_path)
        self.assertTrue(deleted)
        self.assertFalse(delete_drug_by_name("ibuprofen", db_path=self.db_path))

        remaining = load_drugs_from_db(self.db_path)
        self.assertEqual(list(remaining["generic_name_en"]), ["metformin"])

    @patch("src.database_manager.fetch_compound_properties")
    def test_fetch_and_save_drug_from_pubchem(self, mock_fetch: MagicMock) -> None:
        mock_fetch.return_value = {
            "pubchem_cid": 2519,
            "molecular_formula": "C8H10N4O2",
            "molecular_weight": "194.19",
            "smiles": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
            "connectivity_smiles": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
            "xlogp": -0.1,
            "tpsa": 58.4,
            "h_bond_donor_count": 0,
            "h_bond_acceptor_count": 3,
            "pubchem_url": "https://pubchem.ncbi.nlm.nih.gov/compound/2519",
            "pubchem_status": "ok",
        }

        record, action = fetch_and_save_drug_from_pubchem(
            generic_name_en="Caffeine",
            generic_name_zh="咖啡因",
            route="oral",
            db_path=self.db_path,
        )
        self.assertEqual(action, "inserted")
        self.assertEqual(record["pubchem_cid"], 2519)

        df = load_drugs_from_db(self.db_path)
        self.assertEqual(len(df), 1)
        self.assertEqual(df.loc[0, "generic_name_en"], "caffeine")
        self.assertAlmostEqual(float(df.loc[0, "molecular_weight"]), 194.19)


if __name__ == "__main__":
    unittest.main()
