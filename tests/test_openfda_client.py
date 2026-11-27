"""src.openfda_client 模块单元测试。

运行方式：
    python -m unittest discover -s tests -v
"""

from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.openfda_client import fetch_openfda_label, parse_openfda_label_payload  # noqa: E402


class TestOpenFDAClient(unittest.TestCase):
    """验证 openFDA JSON 解析与异常保护逻辑。"""

    def test_parse_valid_payload(self) -> None:
        sample_payload = {
            "meta": {
                "last_updated": "2026-11-26",
                "disclaimer": "Sample disclaimer",
            },
            "results": [
                {
                    "effective_time": "20250101",
                    "openfda": {
                        "brand_name": ["DECADRON"],
                        "generic_name": ["DEXAMETHASONE"],
                        "manufacturer_name": ["Sample Pharma"],
                        "route": ["ORAL"],
                    },
                    "indications_and_usage": ["Anti-inflammatory use."],
                    "warnings": ["Use with caution."],
                }
            ],
        }

        parsed = parse_openfda_label_payload(sample_payload)
        self.assertEqual(parsed["metadata"]["brand_name"], "DECADRON")
        self.assertEqual(parsed["metadata"]["last_updated"], "2026-11-26")
        self.assertEqual(len(parsed["sections"]), 2)
        self.assertEqual(parsed["sections"][0]["key"], "indications_and_usage")
        self.assertEqual(parsed["sections"][1]["key"], "warnings")

    def test_parse_empty_results_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            parse_openfda_label_payload({"meta": {}, "results": []})

    def test_invalid_url_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            fetch_openfda_label("ftp://invalid.example.com/label.json")

    @patch("src.openfda_client.requests.get")
    def test_fetch_openfda_label_with_mock(self, mock_get: MagicMock) -> None:
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "meta": {"last_updated": "2026-11-26"},
            "results": [
                {
                    "openfda": {"brand_name": ["TYLENOL"]},
                    "indications_and_usage": ["Temporarily reduces fever."],
                }
            ],
        }
        mock_get.return_value = mock_response

        parsed = fetch_openfda_label(
            "https://api.fda.gov/drug/label.json?search=openfda.generic_name:acetaminophen&limit=1"
        )
        self.assertEqual(parsed["metadata"]["brand_name"], "TYLENOL")
        self.assertEqual(parsed["sections"][0]["content"], "Temporarily reduces fever.")


if __name__ == "__main__":
    unittest.main()
