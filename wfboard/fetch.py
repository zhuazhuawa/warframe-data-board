"""下载官方数据：动态 worldState + 中/英文导出表，并生成名称索引。"""

from __future__ import annotations

import json
import lzma
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import config as C

# 只用这些导出表来建名称索引（都是官方 Public Export 里的东西）
NAME_MODULE_BASES = (
    "ExportResources",
    "ExportRecipes",
    "ExportUpgrades",
    "ExportWeapons",
    "ExportWarframes",
    "ExportSentinels",
    "ExportGear",
    "ExportKeys",
    "ExportRelicArcane",
    "ExportCustoms",
    "ExportFusionBundles",
    "ExportDrones",
    "ExportFlavour",
    "ExportRegions",
    "ExportSortieRewards",
)


def _get(url: str, timeout: int = C.TIMEOUT) -> bytes:
    last: Exception | None = None
    for attempt in range(1, C.RETRIES + 1):
        req = urllib.request.Request(url, headers={"User-Agent": C.UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(1.4 * attempt)
    raise RuntimeError(f"{url} 下载失败：{last}")


# --------------------------------------------------------------------------- #
# 官方动态数据
# --------------------------------------------------------------------------- #
def download_worldstate(force: bool = False) -> dict:
    dest = C.DATA_DIR / "worldState.json"
    stamp = C.DATA_DIR / "worldState.stamp"
    fresh = (
        dest.exists()
        and stamp.exists()
        and time.time() - stamp.stat().st_mtime < C.CACHE_HOURS * 3600
    )
    if fresh and not force:
        return json.loads(dest.read_text(encoding="utf-8"))
    raw = _get(C.WORLDSTATE_URL)
    C.DATA_DIR.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)
    stamp.write_text(str(int(time.time())), encoding="utf-8")
    return json.loads(raw.decode("utf-8", "replace"))


# --------------------------------------------------------------------------- #
# 官方导出表（物品名 / 节点名 / 奖励池）
# --------------------------------------------------------------------------- #
def _index(lang: str) -> dict[str, str]:
    """{文件名: 完整条目}，条目形如 ExportResources_zh.json!00_Ip3PK..."""
    raw = _get(C.INDEX_URL.format(lang=lang))
    text = None
    try:
        text = lzma.decompress(raw).decode("utf-8")
    except lzma.LZMAError:
        # 官方偶尔回一个残缺文件：跳过 13 字节头按裸 LZMA1 解
        for _ in range(2):
            raw = _get(C.INDEX_URL.format(lang=lang))
            try:
                text = lzma.decompress(raw).decode("utf-8")
                break
            except lzma.LZMAError:
                continue
        if text is None:
            text = lzma.LZMADecompressor(
                format=lzma.FORMAT_RAW,
                filters=[{"id": lzma.FILTER_LZMA1, "dict_size": 1 << 20}],
            ).decompress(raw[13:]).decode("utf-8")
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if line:
            out[line.split("!")[0]] = line
    return out


def download_exports(force: bool = False) -> dict[str, dict[str, Path]]:
    """确保中/英文导出表都在本地，返回 {lang: {模块名: 路径}}。"""
    C.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    result: dict[str, dict[str, Path]] = {}
    for lang in ("zh", "en"):
        index = _index(lang)
        have: dict[str, Path] = {}
        for module, entry in index.items():
            if module.split("_")[0] not in NAME_MODULE_BASES:
                continue
            dest = C.CACHE_DIR / f"{lang}_{module}"
            stale = (
                force
                or not dest.exists()
                or time.time() - dest.stat().st_mtime > C.EXPORT_CACHE_HOURS * 3600
            )
            if stale:
                dest.write_bytes(_get(C.MANIFEST_BASE + entry))
            have[module] = dest
        result[lang] = have
    return result


def _community_nodes(lang: str, force: bool = False) -> dict:
    """社区节点对照表（中/英文各一份），用于补齐官方导出未收录的航道战节点。"""
    url = C.COMMUNITY_NODES_URLS.get(lang)
    if not url:
        return {}
    C.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    dest = C.CACHE_DIR / f"community_solNodes_{lang}.json"
    stale = (
        force
        or not dest.exists()
        or time.time() - dest.stat().st_mtime > C.COMMUNITY_CACHE_HOURS * 3600
    )
    if stale:
        try:
            dest.write_bytes(_get(url))
        except (urllib.error.URLError, OSError):
            if not dest.exists():
                return {}
    try:
        data = json.loads(dest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def augment_names_with_community(names: dict, force: bool = False) -> dict:
    """把社区节点表并入名称索引：官方导出已有的节点不覆盖，缺失的补齐中英文名。

    社区表的名称带所属比邻星域后缀（如「奥加尔星团 （地球比邻星域）」），
    这里拆成节点名 + 星系名，交给页面按语言分别展示。
    """
    nodes = names.setdefault("nodes", {})
    changed = False
    for lang in ("zh", "en"):
        for node_id, row in _community_nodes(lang, force=force).items():
            if not isinstance(row, dict):
                continue
            value = str(row.get("value") or "").strip()
            if not value:
                continue
            entry = nodes.setdefault(node_id, {})
            if entry.get(lang):
                continue
            match = re.match(r"^(?P<name>.+?)\s*[（(](?P<region>[^（()）]+)[）)]\s*$", value)
            if match:
                entry[lang] = match.group("name").strip()
                entry.setdefault(f"system_{lang}", match.group("region").strip())
            else:
                entry[lang] = value
            changed = True
    if changed:
        C.NAMES_FILE.write_text(
            json.dumps(names, ensure_ascii=False), encoding="utf-8"
        )
    return names


def _records(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        for value in data.values():
            if isinstance(value, list):
                return [r for r in value if isinstance(r, dict)]
        return []
    return [r for r in data if isinstance(r, dict)]


def build_names(exports: dict[str, dict[str, Path]], force: bool = False) -> dict:
    """把中英文导出表压成三张索引：完整唯一名、尾名、节点。"""
    if C.NAMES_FILE.exists() and not force and C.CACHE_DIR.exists():
        return json.loads(C.NAMES_FILE.read_text(encoding="utf-8"))

    exact: dict[str, dict] = {}
    tail: dict[str, dict] = {}
    nodes: dict[str, dict] = {}
    for lang, key in (("zh", "zh"), ("en", "en")):
        for module, path in exports.get(lang, {}).items():
            try:
                rows = _records(path)
            except json.JSONDecodeError:
                continue
            is_region = module.startswith("ExportRegions")
            for row in rows:
                unique = row.get("uniqueName")
                name = row.get("name")
                if not unique or not name:
                    continue
                if is_region:
                    # 节点标签（SolNode94）→ 节点名 + 所属星球
                    rec = nodes.setdefault(unique.split("/")[-1], {})
                    rec[key] = name
                    system = row.get("systemName")
                    if system:
                        rec[f"system_{key}"] = system
                    continue
                exact.setdefault(unique, {})[key] = name
                tail.setdefault(unique.rstrip("/").split("/")[-1], {})[key] = name

    payload = {"exact": exact, "tail": tail, "nodes": nodes}
    C.NAMES_FILE.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return payload


def load_names() -> dict:
    if C.NAMES_FILE.exists():
        return json.loads(C.NAMES_FILE.read_text(encoding="utf-8"))
    return {"exact": {}, "tail": {}, "nodes": {}}
