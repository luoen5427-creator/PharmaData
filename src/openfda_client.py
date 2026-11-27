"""openFDA 官方药品说明书（JSON 接口）获取与结构化解析模块。

负责把 `official_source_url` 返回的原始 JSON 数据整理为可读的分段摘要，
供 Streamlit 页面在站内直接展示，同时保留来源元数据与免责声明。
"""

from typing import Any

import requests

# 按药学阅读习惯排列说明书核心段落：(候选 JSON 字段名列表, 中文展示标题)
LABEL_SECTION_SPECS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("boxed_warning",), "黑框警告（Boxed Warning）"),
    (("indications_and_usage",), "适应症与用途（Indications and Usage）"),
    (("dosage_and_administration",), "用法用量（Dosage and Administration）"),
    (("contraindications",), "禁忌症（Contraindications）"),
    (("warnings_and_cautions", "warnings"), "警告与注意事项（Warnings）"),
    (("adverse_reactions",), "不良反应（Adverse Reactions）"),
    (("drug_interactions",), "药物相互作用（Drug Interactions）"),
    (("clinical_pharmacology",), "临床药理（Clinical Pharmacology）"),
    (("description",), "药物描述（Description）"),
)


def _join_text_field(value: Any) -> str:
    """将 openFDA 中的字符串或字符串列表规范化为整洁文本。"""
    if isinstance(value, list):
        parts = [str(item).strip() for item in value if str(item).strip()]
        return "\n\n".join(parts)
    if value is None:
        return ""
    return str(value).strip()


def _join_meta_list(openfda_info: dict[str, Any], key: str) -> str:
    """从 openfda 元数据字典中提取并拼接字符串列表。"""
    raw = openfda_info.get(key)
    if isinstance(raw, list):
        items = [str(item).strip() for item in raw if str(item).strip()]
        return "、".join(items) if items else "未提供"
    if raw:
        return str(raw).strip()
    return "未提供"


def parse_openfda_label_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """将 openFDA label.json 返回的原始字典解析为结构化展示数据。

    参数:
        payload: openFDA 接口返回的完整 JSON 字典。

    返回:
        包含元数据（metadata）和说明书核心段落列表（sections）的字典。
    """
    if not isinstance(payload, dict):
        raise ValueError("接口返回格式不是有效的 JSON 对象。")

    results = payload.get("results")
    if not isinstance(results, list) or not results:
        raise ValueError("openFDA 接口未返回匹配的药品说明书记录。")

    record = results[0]
    if not isinstance(record, dict):
        raise ValueError("说明书记录结构异常。")

    meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
    openfda_info = record.get("openfda") if isinstance(record.get("openfda"), dict) else {}

    sections: list[dict[str, str]] = []
    for candidate_keys, title in LABEL_SECTION_SPECS:
        for field_key in candidate_keys:
            text = _join_text_field(record.get(field_key))
            if text:
                sections.append(
                    {
                        "key": field_key,
                        "title": title,
                        "content": text,
                    }
                )
                break

    return {
        "metadata": {
            "last_updated": str(meta.get("last_updated", "未知")),
            "disclaimer": str(meta.get("disclaimer", "")),
            "effective_time": str(record.get("effective_time", "未知")),
            "brand_name": _join_meta_list(openfda_info, "brand_name"),
            "generic_name": _join_meta_list(openfda_info, "generic_name"),
            "manufacturer_name": _join_meta_list(openfda_info, "manufacturer_name"),
            "route": _join_meta_list(openfda_info, "route"),
        },
        "sections": sections,
    }


def fetch_openfda_label(url: str, timeout: int = 10) -> dict[str, Any]:
    """请求指定的 openFDA JSON 地址并返回解析后的说明书摘要。"""
    clean_url = url.strip()
    if not clean_url.startswith(("http://", "https://")):
        raise ValueError(f"无效的来源链接：{clean_url}")

    try:
        response = requests.get(clean_url, timeout=timeout)
        response.raise_for_status()
        payload = response.json()
    except requests.Timeout as exc:
        raise RuntimeError("请求 FDA 官方接口超时，请检查网络后重试。") from exc
    except requests.RequestException as exc:
        raise RuntimeError(f"无法连接 FDA 官方接口：{exc}") from exc
    except ValueError as exc:
        raise RuntimeError("FDA 官方接口返回的不是合法 JSON 数据。") from exc

    return parse_openfda_label_payload(payload)
