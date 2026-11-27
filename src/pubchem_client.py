"""PubChem 化合物理化性质获取与数据补充模块（V1.0）。

遵循 PharmaData 药学数据规范：
1. 仅读取 data/raw/ 下的原始数据，绝不覆盖原始文件。
2. 补充后的结果输出到 data/processed/drugs_enriched.csv。
3. 为每条记录保留 pubchem_cid、pubchem_url、pubchem_fetched_at 与 pubchem_status，确保可追溯。
"""

from datetime import datetime
from pathlib import Path
import sys
import time
from typing import Any
from urllib.parse import quote

import pandas as pd
import requests

# 确保单独运行本文件时也能正确导入同项目的 src.data_import
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_import import DEFAULT_RAW_DATA_PATH, load_drug_data  # noqa: E402

DEFAULT_ENRICHED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "drugs_enriched.csv"

# 请求的 PubChem PUG REST 字段名
PUBCHEM_PROPERTIES: tuple[str, ...] = (
    "MolecularFormula",
    "MolecularWeight",
    "SMILES",
    "ConnectivitySMILES",
    "XLogP",
    "TPSA",
    "HBondDonorCount",
    "HBondAcceptorCount",
)

# PubChem 返回字段名 -> 项目内部统一使用的 snake_case 列名
FIELD_RENAME_MAP: dict[str, str] = {
    "CID": "pubchem_cid",
    "MolecularFormula": "molecular_formula",
    "MolecularWeight": "molecular_weight",
    "SMILES": "smiles",
    "ConnectivitySMILES": "connectivity_smiles",
    "XLogP": "xlogp",
    "TPSA": "tpsa",
    "HBondDonorCount": "h_bond_donor_count",
    "HBondAcceptorCount": "h_bond_acceptor_count",
}

NUMERIC_COLUMNS: tuple[str, ...] = (
    "molecular_weight",
    "xlogp",
    "tpsa",
    "h_bond_donor_count",
    "h_bond_acceptor_count",
)


def _empty_pubchem_record(status: str) -> dict[str, Any]:
    """生成一条字段齐全的空记录，保证查询失败时表格列结构依然一致。"""
    record: dict[str, Any] = {target_col: None for target_col in FIELD_RENAME_MAP.values()}
    record["pubchem_url"] = None
    record["pubchem_status"] = status
    return record


def build_pubchem_property_url(compound_name: str) -> str:
    """根据英文药名构建 PubChem PUG REST 查询 URL（自动处理空格等特殊字符）。"""
    encoded_name = quote(compound_name.strip())
    properties_str = ",".join(PUBCHEM_PROPERTIES)
    return (
        f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
        f"{encoded_name}/property/{properties_str}/JSON"
    )


def parse_pubchem_property_response(payload: dict[str, Any]) -> dict[str, Any]:
    """从 PubChem 返回的 JSON 中提取第一条匹配记录并映射为 snake_case 字段。"""
    props_list = payload.get("PropertyTable", {}).get("Properties", [])
    if not isinstance(props_list, list) or not props_list:
        return _empty_pubchem_record("not_found")

    raw_props = props_list[0]
    record: dict[str, Any] = {}
    for pubchem_key, target_col in FIELD_RENAME_MAP.items():
        record[target_col] = raw_props.get(pubchem_key)

    cid = record.get("pubchem_cid")
    record["pubchem_url"] = f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}" if cid else None
    record["pubchem_status"] = "ok"
    return record


def fetch_compound_properties(compound_name: str, timeout: int = 10) -> dict[str, Any]:
    """向 PubChem 请求单个化合物的理化性质；遇到未收录或网络异常时安全降级。"""
    clean_name = str(compound_name).strip()
    if not clean_name:
        return _empty_pubchem_record("empty_name")

    url = build_pubchem_property_url(clean_name)
    try:
        response = requests.get(url, timeout=timeout)
        if response.status_code == 404:
            return _empty_pubchem_record("not_found")
        response.raise_for_status()
        payload = response.json()
    except requests.Timeout:
        return _empty_pubchem_record("timeout")
    except (requests.RequestException, ValueError):
        return _empty_pubchem_record("request_error")

    return parse_pubchem_property_response(payload)


def enrich_drug_dataframe(
    df: pd.DataFrame,
    name_column: str = "generic_name_en",
    pause_seconds: float = 0.25,
) -> pd.DataFrame:
    """逐行查询药物的 PubChem 理化性质，合并为新的 DataFrame 返回。"""
    if name_column not in df.columns:
        raise ValueError(f"数据表中缺少用于查询的药名列：{name_column}")

    fetched_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    enriched_rows: list[dict[str, Any]] = []

    for idx, drug_name in enumerate(df[name_column]):
        row_result = fetch_compound_properties(str(drug_name))
        row_result["pubchem_fetched_at"] = fetched_at
        enriched_rows.append(row_result)

        # PubChem 建议控制请求频率（不超过每秒 5 次），最后一条之后无需等待
        if pause_seconds > 0 and idx < len(df) - 1:
            time.sleep(pause_seconds)

    pubchem_df = pd.DataFrame(enriched_rows, index=df.index)
    result_df = pd.concat([df.copy(), pubchem_df], axis=1)

    # PubChem 返回的 MolecularWeight 为字符串，这里统一转为数值型方便后续统计
    for col in NUMERIC_COLUMNS:
        if col in result_df.columns:
            result_df[col] = pd.to_numeric(result_df[col], errors="coerce")

    return result_df


def build_enriched_dataset(
    raw_path: Path = DEFAULT_RAW_DATA_PATH,
    output_path: Path = DEFAULT_ENRICHED_DATA_PATH,
) -> pd.DataFrame:
    """读取原始数据，补充 PubChem 理化性质后保存至 data/processed/。"""
    raw_df = load_drug_data(raw_path, default_data_origin="public_database")
    enriched_df = enrich_drug_dataframe(raw_df)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    enriched_df.to_csv(output_path, index=False, encoding="utf-8-sig")
    return enriched_df


if __name__ == "__main__":
    df_result = build_enriched_dataset()
    ok_count = int((df_result["pubchem_status"] == "ok").sum())
    print(f"处理完成：共 {len(df_result)} 条记录，成功匹配 PubChem {ok_count} 条。")
    print(f"结果已保存至：{DEFAULT_ENRICHED_DATA_PATH}")
