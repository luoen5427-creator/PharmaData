"""SQLite 本地药物数据库管理模块（V1.0 压轴功能）。

特点：
1. 使用 Python 内置 sqlite3 标准库，零额外依赖，数据保存在 database/pharma.db。
2. 所有 SQL 语句均使用参数化占位符 `?`，防止 SQL 注入。
3. 以小写英文通用名 `generic_name_en` 作为唯一约束（UNIQUE），支持“新增或更新（UPSERT）”。
4. 支持输入英文药名后自动调用 PubChem 获取理化性质并持久化入库。
"""

from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import sqlite3
import sys
from typing import Any, Iterator
from urllib.parse import quote

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_cleaning import DEFAULT_CLEANED_DATA_PATH  # noqa: E402
from src.data_import import load_drug_data  # noqa: E402
from src.pubchem_client import (  # noqa: E402
    DEFAULT_ENRICHED_DATA_PATH,
    fetch_compound_properties,
)

DEFAULT_DB_PATH = PROJECT_ROOT / "database" / "pharma.db"

# 数据库 drugs 表业务字段顺序（不含自增 drug_id 与时间戳）
DRUG_DATA_COLUMNS: tuple[str, ...] = (
    "generic_name_en",
    "generic_name_zh",
    "pharmacological_class",
    "example_dosage_forms",
    "route",
    "label_indication_summary",
    "safety_note_for_database",
    "source_dataset",
    "official_source_url",
    "data_origin",
    "pubchem_cid",
    "molecular_formula",
    "molecular_weight",
    "smiles",
    "connectivity_smiles",
    "xlogp",
    "tpsa",
    "h_bond_donor_count",
    "h_bond_acceptor_count",
    "pubchem_url",
    "pubchem_status",
    "pubchem_fetched_at",
)

INT_COLUMNS: set[str] = {"pubchem_cid", "h_bond_donor_count", "h_bond_acceptor_count"}
FLOAT_COLUMNS: set[str] = {"molecular_weight", "xlogp", "tpsa"}

CREATE_DRUGS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS drugs (
    drug_id INTEGER PRIMARY KEY AUTOINCREMENT,
    generic_name_en TEXT NOT NULL UNIQUE,
    generic_name_zh TEXT,
    pharmacological_class TEXT,
    example_dosage_forms TEXT,
    route TEXT,
    label_indication_summary TEXT,
    safety_note_for_database TEXT,
    source_dataset TEXT,
    official_source_url TEXT,
    data_origin TEXT NOT NULL DEFAULT 'public_database',
    pubchem_cid INTEGER,
    molecular_formula TEXT,
    molecular_weight REAL,
    smiles TEXT,
    connectivity_smiles TEXT,
    xlogp REAL,
    tpsa REAL,
    h_bond_donor_count INTEGER,
    h_bond_acceptor_count INTEGER,
    pubchem_url TEXT,
    pubchem_status TEXT,
    pubchem_fetched_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def _now_str() -> str:
    """返回当前本地时间字符串，用于记录入库与更新时间。"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _clean_db_value(column: str, value: Any) -> Any:
    """将 pandas NaN/NA 或空字符串转为 SQLite 标准的 None，并按列转换数值类型。"""
    if value is None or pd.isna(value):
        return None
    if column in INT_COLUMNS:
        num = pd.to_numeric(value, errors="coerce")
        return None if pd.isna(num) else int(num)
    if column in FLOAT_COLUMNS:
        num = pd.to_numeric(value, errors="coerce")
        return None if pd.isna(num) else float(num)

    text = str(value).strip()
    if not text:
        return None
    if column == "generic_name_en":
        return text.lower()
    return text


@contextmanager
def _connect_db(db_path: Path) -> Iterator[sqlite3.Connection]:
    """打开 SQLite 连接并在退出时显式关闭，避免 Windows 下文件被占用锁死。"""
    conn = sqlite3.connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


def init_database(db_path: Path = DEFAULT_DB_PATH) -> Path:
    """初始化 SQLite 数据库文件及 drugs 表结构。"""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with _connect_db(db_path) as conn:
        conn.execute(CREATE_DRUGS_TABLE_SQL)
        conn.commit()
    return db_path


def upsert_drug_record(
    record: dict[str, Any],
    db_path: Path = DEFAULT_DB_PATH,
) -> str:
    """向 drugs 表插入或按 generic_name_en 更新单条药物记录。

    返回:
        "inserted" 表示新增记录，"updated" 表示更新了已有同名药物。
    """
    init_database(db_path)
    en_name = _clean_db_value("generic_name_en", record.get("generic_name_en"))
    if not en_name:
        raise ValueError("英文通用名（generic_name_en）不能为空。")

    now = _now_str()
    normalized = {col: _clean_db_value(col, record.get(col)) for col in DRUG_DATA_COLUMNS}
    normalized["generic_name_en"] = en_name
    if not normalized["data_origin"]:
        normalized["data_origin"] = "public_database"

    insert_cols = (*DRUG_DATA_COLUMNS, "created_at", "updated_at")
    placeholders = ", ".join(["?"] * len(insert_cols))
    update_assignments = ", ".join(
        f"{col} = excluded.{col}"
        for col in (*DRUG_DATA_COLUMNS, "updated_at")
        if col != "generic_name_en"
    )

    sql = (
        f"INSERT INTO drugs ({', '.join(insert_cols)}) "
        f"VALUES ({placeholders}) "
        f"ON CONFLICT(generic_name_en) DO UPDATE SET {update_assignments};"
    )
    values = [normalized[col] for col in DRUG_DATA_COLUMNS] + [now, now]

    with _connect_db(db_path) as conn:
        exists = conn.execute(
            "SELECT 1 FROM drugs WHERE generic_name_en = ?;", (en_name,)
        ).fetchone()
        conn.execute(sql, values)
        conn.commit()

    return "updated" if exists else "inserted"


def import_dataframe_to_db(
    df: pd.DataFrame,
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, int]:
    """将 DataFrame 中的药物记录批量写入 SQLite（按英文通用名去重更新）。"""
    init_database(db_path)
    stats = {"inserted": 0, "updated": 0, "skipped": 0}

    for _, row in df.iterrows():
        row_dict = row.to_dict()
        if not _clean_db_value("generic_name_en", row_dict.get("generic_name_en")):
            stats["skipped"] += 1
            continue
        action = upsert_drug_record(row_dict, db_path=db_path)
        stats[action] += 1

    return stats


def load_drugs_from_db(db_path: Path = DEFAULT_DB_PATH) -> pd.DataFrame:
    """从 SQLite drugs 表读取全部药物记录并返回 DataFrame。"""
    init_database(db_path)
    query_cols = ("drug_id", *DRUG_DATA_COLUMNS, "created_at", "updated_at")
    sql = f"SELECT {', '.join(query_cols)} FROM drugs ORDER BY drug_id ASC;"
    with _connect_db(db_path) as conn:
        return pd.read_sql_query(sql, conn)


def delete_drug_by_name(
    generic_name_en: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> bool:
    """按英文通用名删除一条药物记录；返回是否实际删除了记录。"""
    init_database(db_path)
    clean_en = _clean_db_value("generic_name_en", generic_name_en)
    if not clean_en:
        return False

    with _connect_db(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM drugs WHERE generic_name_en = ?;", (clean_en,)
        )
        conn.commit()
        return cursor.rowcount > 0


def fetch_and_save_drug_from_pubchem(
    generic_name_en: str,
    generic_name_zh: str = "",
    pharmacological_class: str = "",
    example_dosage_forms: str = "",
    route: str = "",
    label_indication_summary: str = "",
    safety_note_for_database: str = "",
    db_path: Path = DEFAULT_DB_PATH,
) -> tuple[dict[str, Any], str]:
    """根据英文药名自动查询 PubChem 理化性质，并将完整记录写入 SQLite。"""
    clean_en = str(generic_name_en).strip().lower()
    if not clean_en:
        raise ValueError("请输入有效的英文通用名（例如：caffeine 或 morphine）。")

    pubchem_props = fetch_compound_properties(clean_en)
    fetched_at = _now_str()

    record: dict[str, Any] = {
        "generic_name_en": clean_en,
        "generic_name_zh": generic_name_zh.strip() or None,
        "pharmacological_class": pharmacological_class.strip() or None,
        "example_dosage_forms": example_dosage_forms.strip().lower() or None,
        "route": route.strip().lower() or None,
        "label_indication_summary": label_indication_summary.strip() or None,
        "safety_note_for_database": safety_note_for_database.strip() or None,
        "source_dataset": "PubChem PUG REST + user entry",
        "official_source_url": (
            f"https://api.fda.gov/drug/label.json?search=openfda.generic_name:{quote(clean_en)}&limit=1"
        ),
        "data_origin": "public_database",
        **pubchem_props,
        "pubchem_fetched_at": fetched_at,
    }
    action = upsert_drug_record(record, db_path=db_path)
    return record, action


def seed_database_from_csv(
    csv_path: Path | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, int]:
    """使用清洗后（或增强后）的 CSV 初始化本地 SQLite 药库。"""
    source_path = csv_path
    if source_path is None:
        source_path = (
            DEFAULT_CLEANED_DATA_PATH
            if DEFAULT_CLEANED_DATA_PATH.exists()
            else DEFAULT_ENRICHED_DATA_PATH
        )
    df = load_drug_data(source_path, default_data_origin="public_database")
    return import_dataframe_to_db(df, db_path=db_path)


if __name__ == "__main__":
    result = seed_database_from_csv()
    loaded = load_drugs_from_db()
    print(f"SQLite 药库初始化完成：{DEFAULT_DB_PATH}")
    print(f"写入统计：{result}，当前库内总记录数：{len(loaded)}")
