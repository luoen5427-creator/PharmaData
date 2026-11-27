"""src.pubchem_client 模块单元测试。

运行方式：
    python -m unittest discover -s tests -v
"""

from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pubchem_client import (  # noqa: E402
    build_pubchem_property_url,
    enrich_drug_dataframe,
    fetch_compound_properties,
    parse_pubchem_property_response,
)


class TestPubChemClient(unittest.TestCase):
    """验证 PubChem URL 构建、JSON 解析与数据框合并逻辑。"""

    def test_build_url_encodes_spaces(self) -> None:
        url = build_pubchem_property_url("insulin glargine")
        self.assertIn("insulin%20glargine", url)
        self.assertTrue(url.startswith("https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"))

    def test_parse_valid_response(self) -> None:
        payload = {
            "PropertyTable": {
                "Properties": [
                    {
                        "CID": 2244,
                        "MolecularFormula": "C9H8O4",
                        "MolecularWeight": "180.16",
                        "SMILES": "CC(=O)OC1=CC=CC=C1C(=O)O",
                        "ConnectivitySMILES": "CC(=O)OC1=CC=CC=C1C(=O)O",
                        "XLogP": 1.2,
                        "TPSA": 63.6,
                        "HBondDonorCount": 1,
                        "HBondAcceptorCount": 4,
                    }
                ]
            }
        }
        parsed = parse_pubchem_property_response(payload)
        self.assertEqual(parsed["pubchem_status"], "ok")
        self.assertEqual(parsed["pubchem_cid"], 2244)
        self.assertEqual(parsed["molecular_formula"], "C9H8O4")
        self.assertEqual(parsed["pubchem_url"], "https://pubchem.ncbi.nlm.nih.gov/compound/2244")

    @patch("src.pubchem_client.requests.get")
    def test_fetch_404_returns_not_found(self, mock_get: MagicMock) -> None:
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response

        result = fetch_compound_properties("unknown_compound_xyz")
        self.assertEqual(result["pubchem_status"], "not_found")
        self.assertIsNone(result["pubchem_cid"])

    @patch("src.pubchem_client.fetch_compound_properties")
    def test_enrich_drug_dataframe_converts_numeric(self, mock_fetch: MagicMock) -> None:
        mock_fetch.return_value = {
            "pubchem_cid": 2244,
            "molecular_formula": "C9H8O4",
            "molecular_weight": "180.16",
            "smiles": "CC(=O)OC1=CC=CC=C1C(=O)O",
            "connectivity_smiles": "CC(=O)OC1=CC=CC=C1C(=O)O",
            "xlogp": 1.2,
            "tpsa": 63.6,
            "h_bond_donor_count": 1,
            "h_bond_acceptor_count": 4,
            "pubchem_url": "https://pubchem.ncbi.nlm.nih.gov/compound/2244",
            "pubchem_status": "ok",
        }
        df = pd.DataFrame([{"generic_name_en": "aspirin"}])
        enriched = enrich_drug_dataframe(df, pause_seconds=0)
        self.assertAlmostEqual(float(enriched["molecular_weight"].iloc[0]), 180.16)
        self.assertEqual(enriched["pubchem_status"].iloc[0], "ok")


if __name__ == "__main__":
    unittest.main()
