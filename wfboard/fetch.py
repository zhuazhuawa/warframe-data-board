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
from .progress import Bar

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


class FetchError(RuntimeError):
    """下载失败（重试后仍不可用）。"""


def _get(url: str, timeout: int = C.TIMEOUT) -> bytes:
    last: Exception | None = None
    for attempt in range(1, C.RETRIES + 1):
        req = urllib.request.Request(url, headers={"User-Agent": C.UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code in (403, 408, 429, 500, 502, 503, 504) and attempt < C.RETRIES:
                time.sleep(min(2.0 * attempt, 8.0))
                continue
            break
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt < C.RETRIES:
                time.sleep(1.4 * attempt)
    raise FetchError(f"{url} 下载失败：{last}")


def _get_first(urls: tuple[str, ...] | list[str], timeout: int = C.TIMEOUT) -> bytes:
    """按顺序试多个镜像地址，全部失败才算失败。"""
    last: Exception | None = None
    for url in urls:
        try:
            return _get(url, timeout=timeout)
        except FetchError as exc:
            last = exc
    raise FetchError(str(last))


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
    try:
        raw = _get(C.WORLDSTATE_URL)
    except FetchError:
        if dest.exists():      # 接口暂时不可用时退回上次的数据，不让整轮更新中断
            return json.loads(dest.read_text(encoding="utf-8"))
        raise
    C.DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".json.part")
    tmp.write_bytes(raw)
    tmp.replace(dest)
    stamp.write_text(str(int(time.time())), encoding="utf-8")
    return json.loads(raw.decode("utf-8", "replace"))


# --------------------------------------------------------------------------- #
# 官方导出表（物品名 / 节点名 / 奖励池）
# --------------------------------------------------------------------------- #
def _decode_index(raw: bytes) -> str:
    try:
        return lzma.decompress(raw).decode("utf-8")
    except lzma.LZMAError:
        # 官方偶尔回一个残缺文件：跳过 13 字节头按裸 LZMA1 解
        return lzma.LZMADecompressor(
            format=lzma.FORMAT_RAW,
            filters=[{"id": lzma.FILTER_LZMA1, "dict_size": 1 << 20}],
        ).decompress(raw[13:]).decode("utf-8")


def _index(lang: str) -> dict[str, str]:
    """{文件名: 完整条目}，条目形如 ExportResources_zh.json!00_Ip3PK..."""
    C.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    mirror = C.CACHE_DIR / f"index_{lang}.txt"
    text: str | None = None
    raw: bytes | None = None
    for attempt in range(1, C.RETRIES + 1):
        try:
            raw = _get_first([url.format(lang=lang) for url in C.INDEX_URLS])
            text = _decode_index(raw)
            break
        except (FetchError, lzma.LZMAError, UnicodeDecodeError):
            if attempt < C.RETRIES:
                time.sleep(1.5 * attempt)
    if text is None:
        # 索引下不到时用上次解出来的文本兜底，让缓存里的导出表仍可复用
        if mirror.exists():
            text = mirror.read_text(encoding="utf-8")
        else:
            raise FetchError(f"导出表索引（{lang}）下载失败，且本地没有可用副本")
    else:
        mirror.write_text(text, encoding="utf-8")
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if line:
            out[line.split("!")[0]] = line
    return out


def download_exports(
    force: bool = False,
    bar: Bar | None = None,
    warn=None,
) -> dict[str, dict[str, Path]]:
    """确保中/英文导出表都在本地，返回 {lang: {模块名: 路径}}。"""
    C.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    pending: list[tuple[str, str, Path, str]] = []
    indexes: dict[str, dict[str, str]] = {}
    for lang in ("zh", "en"):
        index = indexes[lang] = _index(lang)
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
                pending.append((lang, module, dest, entry))

    if bar is not None:
        bar.total = len(pending)
        bar.update(0)
    failed: list[str] = []
    for done, (lang, module, dest, entry) in enumerate(pending, start=1):
        try:
            data = _get(C.MANIFEST_BASE + entry)
        except FetchError:
            if dest.exists():       # 拿不到新版就先用旧文件，不让整轮更新中断
                failed.append(module)
            else:
                raise FetchError(f"导出表 {module} 下载失败，本地也没有可用副本")
        else:
            tmp = dest.with_suffix(dest.suffix + ".part")
            tmp.write_bytes(data)
            tmp.replace(dest)
        if bar is not None:
            bar.update(done, module)
    if bar is not None:
        bar.close(f"跳过 {len(failed)} 张" if failed else "")
    if failed and warn is not None:
        warn(f"{len(failed)} 张导出表未更新（沿用本地旧文件）：{'、'.join(failed[:6])}"
             + ("…" if len(failed) > 6 else ""))

    result: dict[str, dict[str, Path]] = {}
    for lang in ("zh", "en"):
        have: dict[str, Path] = {}
        for module in indexes[lang]:
            base = module.split("_")[0]
            if base not in NAME_MODULE_BASES:
                continue
            dest = C.CACHE_DIR / f"{lang}_{module}"
            if dest.exists():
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
        except (FetchError, OSError):
            if not dest.exists():
                return {}
    try:
        data = json.loads(dest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def augment_names_with_community(names: dict, force: bool = False, bar: Bar | None = None) -> dict:
    """把社区节点表并入名称索引：官方导出已有的节点不覆盖，缺失的补齐中英文名。

    社区表的名称带所属比邻星域后缀（如「奥加尔星团 （地球比邻星域）」），
    这里拆成节点名 + 星系名，交给页面按语言分别展示。
    """
    nodes = names.setdefault("nodes", {})
    changed = False
    if bar is not None:
        bar.total = 2
        bar.update(0)
    for done, lang in enumerate(("zh", "en"), start=1):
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
        if bar is not None:
            bar.update(done, lang)
    if bar is not None:
        bar.close()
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
