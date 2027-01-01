"""可选模块：社区成交行情。

官方只发紫卡价格，其他物品的价格只能取自社区站 warframe.market 的公开接口：
  * GET /v2/items                     全部可交易物品目录（带中英名）
  * GET /v1/items/{slug}/statistics   该物品按天/按小时的成交统计
守它的公开规则：每秒 ≤3 个请求（这里 2 个）、带可识别 UA、单品缓存 20 小时。
"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from . import config as C

_LOCK = threading.Lock()
_NEXT_AT = [0.0]


def _throttle() -> None:
    with _LOCK:
        now = time.monotonic()
        wait = _NEXT_AT[0] - now
        if wait > 0:
            time.sleep(wait)
            now = time.monotonic()
        _NEXT_AT[0] = now + 1.0 / C.MARKET_RPS


def _get_json(url: str) -> dict:
    last: Exception | None = None
    for attempt in range(1, C.RETRIES + 1):
        _throttle()
        req = urllib.request.Request(url, headers=C.MARKET_HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=C.TIMEOUT) as resp:
                return json.loads(resp.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code in (429, 509):
                time.sleep(2.5 * attempt)
                continue
            if 400 <= exc.code < 500:
                raise
            time.sleep(1.5 * attempt)
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(1.5 * attempt)
    raise RuntimeError(f"{url} 抓取失败：{last}")


# --------------------------------------------------------------------------- #
# 目录
# --------------------------------------------------------------------------- #
def fetch_catalog(force: bool = False) -> list[dict]:
    dest = C.CACHE_DIR / "market_catalog.json"
    if dest.exists() and not force and time.time() - dest.stat().st_mtime < C.MARKET_CACHE_HOURS * 3600:
        return json.loads(dest.read_text(encoding="utf-8"))
    payload = _get_json(C.MARKET_CATALOG_URL)
    items = payload.get("data") or []
    if not items:
        raise RuntimeError("行情目录返回空数据")
    C.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return items


# --------------------------------------------------------------------------- #
# 单品成交统计
# --------------------------------------------------------------------------- #
def _num(value):
    try:
        return round(float(value), 1)
    except (TypeError, ValueError):
        return None


def _slim(payload: dict) -> list[list]:
    """按「日期 + 卡级」取出成交记录。

    MOD 和赋能分等级成交（同一天 0 级和满级各有一条），必须分开存，
    否则同一天的记录会互相覆盖，价格就串成一条乱线。
    """
    closed = (payload.get("payload") or {}).get("statistics_closed") or {}
    source = list(closed.get("90days") or [])
    if not source:
        by_day: dict[tuple[str, int], dict] = {}
        for point in closed.get("48hours") or []:
            stamp = str(point.get("datetime") or "")[:10]
            rank = int(point.get("mod_rank") or 0)
            if stamp:
                by_day[(stamp, rank)] = point
        source = [by_day[k] for k in sorted(by_day)]
    rows: dict[tuple[str, int], dict] = {}
    for point in source:
        stamp = str(point.get("datetime") or "")[:10]
        rank = int(point.get("mod_rank") or 0)
        if stamp:
            rows[(stamp, rank)] = point
    keep = set(sorted({stamp for stamp, _ in rows})[-C.MARKET_KEEP_DAYS:])
    out = []
    for stamp, rank in sorted(rows):
        if stamp not in keep:
            continue
        p = rows[(stamp, rank)]
        out.append([stamp, int(p.get("volume") or 0), _num(p.get("min_price")),
                    _num(p.get("max_price")), _num(p.get("avg_price")), _num(p.get("median")), rank])
    return out


CACHE_VERSION = 2   # 2 = 每条记录带 mod_rank；版本不符的旧缓存会自动重抓


def fetch_item(slug: str, force: bool = False) -> dict:
    dest = C.CACHE_DIR / "market" / f"{slug}.json"
    if dest.exists() and not force and time.time() - dest.stat().st_mtime < C.MARKET_CACHE_HOURS * 3600:
        try:
            cached = json.loads(dest.read_text(encoding="utf-8"))
            if cached.get("v") == CACHE_VERSION:
                return cached
        except json.JSONDecodeError:
            pass
    try:
        payload = _get_json(C.MARKET_STATS_URL.format(slug=slug))
    except urllib.error.HTTPError as exc:
        record = {"v": CACHE_VERSION, "slug": slug, "days": [], "error": str(exc.code)}
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(record), encoding="utf-8")
        return record
    record = {
        "v": CACHE_VERSION,
        "slug": slug,
        "fetched": datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "days": _slim(payload),
    }
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    return record


def fetch_all(force: bool = False, on_progress: Callable[[int, int, str], None] | None = None) -> dict[str, dict]:
    catalog = fetch_catalog(force=force)
    slugs = [item["slug"] for item in catalog if item.get("slug")]
    total = len(slugs)
    done = 0
    records: dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=C.MARKET_WORKERS) as pool:
        futures = {pool.submit(fetch_item, slug, force): slug for slug in slugs}
        for future in as_completed(futures):
            slug = futures[future]
            try:
                records[slug] = future.result()
            except Exception as exc:  # noqa: BLE001
                records[slug] = {"slug": slug, "days": [], "error": str(exc)}
            done += 1
            if on_progress:
                on_progress(done, total, slug)
    return records


def load_cached(slugs: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for slug in slugs:
        path = C.CACHE_DIR / "market" / f"{slug}.json"
        if path.exists():
            try:
                rec = json.loads(path.read_text(encoding="utf-8"))
                if rec.get("v") == CACHE_VERSION:
                    out[slug] = rec
            except json.JSONDecodeError:
                continue
    return out


# --------------------------------------------------------------------------- #
# 数据集
# --------------------------------------------------------------------------- #
def categorize(tags) -> str:
    tags = {str(t).lower() for t in tags or []}
    if "arcane_enhancement" in tags or "arcane" in tags:
        return "arcane"
    if "set" in tags and "prime" in tags:
        return "prime_set"
    if "mod" in tags:
        return "mod"
    if "prime" in tags:
        return "prime_part"
    if "relic" in tags:
        return "relic"
    if "fish" in tags:
        return "fish"
    return "misc"


def _window(points: list[tuple[int, int, float]], lo: int, hi: int) -> tuple[float | None, int]:
    total = 0
    weighted = 0.0
    for idx, vol, med in points:
        if lo <= idx < hi and vol > 0 and med:
            total += vol
            weighted += med * vol
    if not total:
        return None, 0
    return round(weighted / total, 1), total


def build_dataset(catalog: list[dict], records: dict[str, dict]) -> dict:
    stamps: set[str] = set()
    for rec in records.values():
        for day in rec.get("days") or []:
            if day and day[0]:
                stamps.add(str(day[0])[:10])
    axis = sorted(stamps)[-C.MARKET_KEEP_DAYS:]
    if not axis:
        return {"days": [], "cats": [], "items": []}
    index = {stamp: i for i, stamp in enumerate(axis)}
    n_days = len(axis)

    cats: list[str] = []
    rows: list[list] = []
    for entry in catalog:
        slug = entry.get("slug")
        if not slug:
            continue
        rec = records.get(slug) or {}
        max_rank = int(entry.get("maxRank") or 0)
        # 只保留 0 级和满级：玩家主要交易的这两个档
        wanted = [0] if max_rank <= 0 else [0, max_rank]

        by_rank: dict[int, list[tuple[int, int, float]]] = {}
        for day in rec.get("days") or []:
            if len(day) < 7:
                continue
            stamp, rank = str(day[0])[:10], int(day[6] or 0)
            if stamp not in index or rank not in wanted:
                continue
            vol = int(day[1] or 0)
            med = day[5]
            if vol <= 0 or not med:
                continue
            by_rank.setdefault(rank, []).append((index[stamp], vol, float(med)))

        i18n = entry.get("i18n") or {}
        name_en = ((i18n.get("en") or {}).get("name") or slug).strip()
        name_zh = ((i18n.get("zh-hans") or {}).get("name") or "").strip()
        cat = categorize(entry.get("tags"))

        for rank in wanted:
            points = by_rank.get(rank) or []
            if not points:
                continue
            points.sort()
            if cat not in cats:
                cats.append(cat)

            med7, vol7 = _window(points, n_days - 7, n_days)
            med7p, _ = _window(points, n_days - 14, n_days - 7)
            med30, vol30 = _window(points, n_days - 30, n_days)
            med30p, _ = _window(points, n_days - 60, n_days - 30)

            def pct(now, prev):
                if not now or not prev or prev <= 0:
                    return None
                return round((now - prev) / prev * 100.0, 1)

            last_idx, last_vol, last_med = points[-1]
            days_rank = [d for d in rec.get("days") or [] if len(d) >= 7 and int(d[6] or 0) == rank]
            lows = [d[2] for d in days_rank if d[2]]
            highs = [d[3] for d in days_rank if d[3]]
            series: list[int] = []
            for idx, vol, med in points:
                series.extend([idx, int(round(med)), vol])

            rows.append([
                slug, name_en, name_zh, cats.index(cat),
                int(entry.get("ducats") or 0),
                int(round(last_med)), last_idx, last_vol,
                round(min(lows), 1) if lows else None, round(max(highs), 1) if highs else None,
                med7, pct(med7, med7p), med30, pct(med30, med30p),
                vol7, vol30,
                sum(p[1] for p in points),
                series,
                rank, max_rank, f"{slug}#{rank}",
            ])

    rows.sort(key=lambda r: -(r[15] or 0))
    return {
        "days": axis,
        "cats": cats,
        "cat_labels": [list(C.MARKET_CATEGORY_LABELS.get(c, (c, c))) for c in cats],
        "min_volume_options": C.MARKET_MIN_VOLUME_OPTIONS,
        "min_volume_default": C.MARKET_MIN_VOLUME_DEFAULT,
        "items": rows,
        "items_total": len(catalog),
    }
