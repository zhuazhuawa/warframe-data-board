"""把官方 worldState 解析成看板可直接消费的快照。"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from . import config as C

SYNDICATES = {
    "ArbitersSyndicate": ("均衡仲裁者", "Arbiters of Hexis"),
    "CephalonSudaSyndicate": ("中枢苏达", "Cephalon Suda"),
    "SteelMeridianSyndicate": ("钢铁防线", "Steel Meridian"),
    "PerrinSyndicate": ("佩兰数列", "Perrin Sequence"),
    "RedVeilSyndicate": ("血色面纱", "Red Veil"),
    "NewLokaSyndicate": ("新世间", "New Loka"),
    "NightwaveSyndicate": ("夜波", "Nightwave"),
    "ConclaveSyndicate": ("武形秘仪", "Conclave"),
    "QuillsSyndicate": ("夜羽", "The Quills"),
    "VoxSyndicate": ("索拉里斯之声", "Vox Solaris"),
    "EntratiSyndicate": ("英择谛家族", "Entrati"),
    "NecraloidSyndicate": ("殁世械灵", "Necraloid"),
    "OstronSyndicate": ("Ostron", "Ostron"),
    "CetusSyndicate": ("Ostron", "Ostron"),
    "SolarisSyndicate": ("索拉里斯联盟", "Solaris United"),
    "VentkidsSyndicate": ("通风小子", "Vent Kids"),
    "VentKidsSyndicate": ("通风小子", "Vent Kids"),
    "RadioLegionSyndicate": ("夜波电台", "Nightwave Radio"),
    "CaviaSyndicate": ("科维兽", "Cavia"),
    "EntratiLabSyndicate": ("科维兽", "Cavia"),
    "HexSyndicate": ("六人组", "The Hex"),
    "KahlSyndicate": ("卡尔驻军", "Kahl's Garrison"),
    "ZarimanSyndicate": ("坚守者", "The Holdfasts"),
    "EventSyndicate": ("行动补给", "Operations"),
    "RadioLegionIntermissionSyndicate": ("间歇", "Intermission"),
    "RadioLegionIntermission2Syndicate": ("间歇 II", "Intermission II"),
    "RadioLegionIntermission3Syndicate": ("间歇 III", "Intermission III"),
    "RadioLegionIntermission4Syndicate": ("间歇 IV", "Intermission IV"),
    "RadioLegionIntermission5Syndicate": ("间歇 V", "Intermission V"),
    "RadioLegionIntermission6Syndicate": ("间歇 VI", "Intermission VI"),
}


def syndicate_name(tag: str) -> tuple[str, str]:
    """集团标签转中英文名：先精确查表，再按去后缀的方式匹配，最后退化为英文词组。"""
    if tag in SYNDICATES:
        return SYNDICATES[tag]
    base = tag[:-len("Syndicate")] if tag.endswith("Syndicate") else tag
    for key, value in SYNDICATES.items():
        bare = key[:-len("Syndicate")] if key.endswith("Syndicate") else key
        if bare.lower() == base.lower():
            return value
    words = re.findall(r"[A-Z]+(?![a-z])|[A-Z][a-z]*|\d+", base)
    label = " ".join(words) or base or "Syndicate"
    return (label, label)


# --------------------------------------------------------------------------- #
# 基础解析
# --------------------------------------------------------------------------- #
def ts(value) -> int | None:
    """worldState 的时间有两种写法：{"$date":{"$numberLong":"毫秒"}} 或纯秒。"""
    if value is None:
        return None
    if isinstance(value, dict):
        inner = value.get("$date")
        if isinstance(inner, dict):
            inner = inner.get("$numberLong")
        try:
            return int(int(inner) / 1000)
        except (TypeError, ValueError):
            return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number // 1000 if number > 10_000_000_000 else number


def iso(stamp: int | None) -> str | None:
    if not stamp:
        return None
    return datetime.fromtimestamp(stamp, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def humanize(path: str) -> str:
    """最后兜底：把 /Lotus/Types/Items/MiscItems/PrimeEpitaphSidearmWeapon 拆成人话。"""
    tail = str(path or "").rstrip("/").split("/")[-1]
    tail = re.sub(r"^(MPV|Store|Prisma)", "", tail)
    tail = re.sub(r"(Blueprint|Weapon|PowerSuit|SentinelPowerSuit|Item)$", "", tail)
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", tail).replace("_", " ").strip()
    return words or tail or "?"


def _clean(name: str) -> str:
    """官方导出里少数名字带英文后缀（还常带尾随空格）或 <标签> 前缀，顺手去掉。"""
    text = str(name or "").strip()
    text = re.sub(r"^(<[^>]*>\s*)+", "", text)
    text = re.sub(r"\s+(Store|Blueprint)$", "", text).strip()
    return text


def resolve(names: dict, path: str) -> dict:
    """路径 → {zh, en}，先查完整唯一名，再查尾名，最后按驼峰拆词。"""
    if not path:
        return {"zh": "", "en": ""}
    exact = (names.get("exact") or {}).get(path)
    if exact:
        return {"zh": _clean(exact.get("zh") or exact.get("en") or ""),
                "en": _clean(exact.get("en") or exact.get("zh") or "")}
    tail = (names.get("tail") or {}).get(str(path).rstrip("/").split("/")[-1])
    if tail:
        return {"zh": _clean(tail.get("zh") or tail.get("en") or ""),
                "en": _clean(tail.get("en") or tail.get("zh") or "")}
    guess = humanize(path)
    return {"zh": guess, "en": guess}


def node_name(names: dict, tag: str) -> dict:
    if not tag:
        return {"zh": "", "en": "", "system_zh": "", "system_en": ""}
    tag = str(tag)
    if tag in C.SPECIAL_NODES:
        zh, en = C.SPECIAL_NODES[tag]
        return {"zh": zh, "en": en, "system_zh": "", "system_en": ""}
    hub = re.fullmatch(r"([A-Za-z]+)HUB\d*", tag, re.I)
    if hub:
        planet = hub.group(1)
        zh, en = C.PLANETS.get(planet, (planet, planet))
        return {"zh": f"{zh}中继站", "en": f"{en} Relay", "system_zh": zh, "system_en": en}
    rec = (names.get("nodes") or {}).get(tag)
    if rec:
        return {
            "zh": rec.get("zh") or rec.get("en") or tag,
            "en": rec.get("en") or rec.get("zh") or tag,
            "system_zh": rec.get("system_zh") or "",
            "system_en": rec.get("system_en") or "",
        }
    # 官方导出表没收录这个节点：宁可留空，页面上显示"未知节点"，也不要把内部代号糊上去
    return {"zh": "", "en": "", "system_zh": "", "system_en": "", "raw": tag}


def mission_type(code: str) -> dict:
    zh, en = C.MISSION_TYPES.get(code, (code.replace("MT_", ""), code.replace("MT_", "").title()))
    return {"zh": zh, "en": en}


def faction(code: str) -> dict:
    zh, en = C.FACTIONS.get(code, (code.replace("FC_", ""), code.replace("FC_", "").title()))
    return {"zh": zh, "en": en}


# --------------------------------------------------------------------------- #
# 各区块
# --------------------------------------------------------------------------- #
def _reward_items(names: dict, reward: dict | None) -> list[dict]:
    out = []
    if not isinstance(reward, dict):
        return out
    for key in ("items", "countedItems"):
        for item in reward.get(key) or []:
            name = resolve(names, item.get("ItemType") or "")
            out.append({**name, "count": int(item.get("ItemCount") or 1)})
    return out


def build_baro(names: dict, world: dict, now: int) -> dict:
    traders = world.get("VoidTraders") or []
    if not traders:
        return {"state": "none"}
    trader = traders[0]
    start, end = ts(trader.get("Activation")), ts(trader.get("Expiry"))
    state = "waiting"
    if start and now >= start and (not end or now < end):
        state = "active"
    elif end and now >= end:
        state = "gone"
    items = []
    for row in trader.get("Manifest") or []:
        name = resolve(names, row.get("ItemType") or "")
        items.append({
            **name,
            "ducats": int(row.get("Ducats") or 0),
            "credits": int(row.get("Credits") or row.get("RegularPrice") or 0),
            "aya": int(row.get("PrimePrice") or 0),
            "count": int(row.get("ItemCount") or 1),
        })
    items.sort(key=lambda r: (-(r["ducats"] or 0), r["en"]))
    return {
        "state": state,
        "character": trader.get("Character") or "Baro'Ki Teel",
        "node": node_name(names, trader.get("Node") or ""),
        "start": iso(start),
        "end": iso(end),
        "items": items,
    }


def build_varzia(names: dict, world: dict, now: int) -> dict:
    traders = world.get("PrimeVaultTraders") or []
    if not traders:
        return {"state": "none"}
    trader = traders[0]
    start, end = ts(trader.get("Activation")), ts(trader.get("Expiry"))
    state = "active" if (start and now >= start and (not end or now < end)) else "waiting"
    items = []
    for row in trader.get("Manifest") or []:
        name = resolve(names, row.get("ItemType") or "")
        items.append({
            **name,
            # 遗物用普通阿耶结算（RegularPrice），Prime 装备用御品阿耶（PrimePrice）
            "aya": int(row.get("RegularPrice") or 0),
            "regal": int(row.get("PrimePrice") or 0),
            "count": int(row.get("ItemCount") or 1),
        })
    items.sort(key=lambda r: (-(r["regal"] or 0), -(r["aya"] or 0), r["en"]))
    return {
        "state": state,
        "node": node_name(names, trader.get("Node") or ""),
        "start": iso(start),
        "end": iso(end),
        "items": items,
    }


def build_darvo(names: dict, world: dict, now: int) -> dict | None:
    deals = world.get("DailyDeals") or []
    if not deals:
        return None
    deal = deals[0]
    return {
        "item": resolve(names, deal.get("StoreItem") or ""),
        "discount": int(deal.get("Discount") or 0),
        "original": int(deal.get("OriginalPrice") or 0),
        "sale": int(deal.get("SalePrice") or 0),
        "total": int(deal.get("AmountTotal") or 0),
        "sold": int(deal.get("AmountSold") or 0),
        "start": iso(ts(deal.get("Activation"))),
        "end": iso(ts(deal.get("Expiry"))),
    }


def calendar_todo(code: str) -> dict:
    """把 CalendarKillTechrotEnemiesWithMeleeMedium 这类代号拆成中文待办。"""
    zh_target = {"Enemies": "敌人", "TechrotEnemies": "Techrot 敌人", "ScaldraEnemies": "Scaldra 敌人", "Tank": "坦克"}
    en_target = {"Enemies": "Enemies", "TechrotEnemies": "Techrot", "ScaldraEnemies": "Scaldra", "Tank": "Tank"}
    zh_method = {"WithAbilities": ("用技能", "with Abilities"), "WithMelee": ("用近战", "with Melee")}
    zh_diff = {"Easy": "简单", "Medium": "中等", "Hard": "困难"}
    s = code[8:] if code.startswith("Calendar") else code
    if not s.startswith("Kill"):
        return {"zh": humanize(code), "en": humanize(code)}
    s = s[4:]
    diff = next((d for d in ("Easy", "Medium", "Hard") if s.endswith(d)), "")
    if diff:
        s = s[: -len(diff)]
    method = next((m for m in ("WithAbilities", "WithMelee") if m in s), "")
    if method:
        s = s.replace(method, "")
    target_zh = zh_target.get(s, humanize(s))
    target_en = en_target.get(s, humanize(s))
    count = None
    if diff:
        table = C.CALENDAR_TODO_COUNTS.get(s + method) if method else C.CALENDAR_TODO_COUNTS.get(s)
        if table:
            count = table[{"Easy": 0, "Medium": 1, "Hard": 2}[diff]]
    if s == "Tank":
        zh, en = "击毁坦克 ×1", "Destroy the tank x1"
    elif method:
        sep = " " if target_zh[:1].isascii() else ""
        zh = f"{zh_method[method][0]}击杀 {count} 名{sep}{target_zh}" if count else f"{zh_method[method][0]}击杀{target_zh}"
        en = f"Kill {count} {target_en} {zh_method[method][1]}" if count else f"Kill {target_en} {zh_method[method][1]}"
    else:
        sep = " " if target_zh[:1].isascii() else ""
        zh = f"击杀 {count} 名{sep}{target_zh}" if count else f"击杀{target_zh}"
        en = f"Kill {count} {target_en}" if count else f"Kill {target_en}"
    if diff:
        zh += f"（{zh_diff[diff]}）"
        en += f" ({diff})"
    return {"zh": zh, "en": en}


def build_archon(names: dict, world: dict, now: int) -> dict:
    """每周执政官猎杀：官方 worldState 里叫 LiteSorties。"""
    rows = world.get("LiteSorties") or []
    if not rows:
        return {"state": "none"}
    row = rows[0]
    start, end = ts(row.get("Activation")), ts(row.get("Expiry"))
    state = "active" if (start and now >= start and (not end or now < end)) else "waiting"
    boss_code = str(row.get("Boss") or "")
    boss_zh, boss_en = C.SORTIE_BOSSES.get(
        boss_code, (boss_code.replace("SORTIE_BOSS_", ""), boss_code.replace("SORTIE_BOSS_", "").title()))
    shard_zh, shard_en = C.ARCHON_SHARDS.get(boss_code, ("执政官源力石", "Archon Shard"))
    missions = []
    for variant in row.get("Missions") or []:
        missions.append({
            "type": mission_type(str(variant.get("missionType") or "")),
            "node": node_name(names, str(variant.get("node") or "")),
        })
    return {
        "state": state,
        "boss": {"zh": boss_zh, "en": boss_en},
        "shard": {"zh": shard_zh, "en": shard_en},
        "start": iso(start),
        "end": iso(end),
        "missions": missions,
    }


def build_calendar(names: dict, world: dict, now: int) -> dict:
    """1999 日历：本周每天的待办与奖励。"""
    seasons = world.get("KnownCalendarSeasons") or []
    if not seasons:
        return {"state": "none"}
    season = seasons[0]
    start, end = ts(season.get("Activation")), ts(season.get("Expiry"))
    days = []
    for entry in season.get("Days") or []:
        todos, prizes = [], []
        for ev in entry.get("events") or []:
            kind = str(ev.get("type") or "")
            path = ev.get("reward") or ev.get("challenge") or ""
            if not path:
                continue
            code = str(path).split("/")[-1]
            if kind == "CET_CHALLENGE":
                todos.append(calendar_todo(code))
            elif kind == "CET_REWARD":
                zh, en = C.CALENDAR_REWARDS.get(code, (None, None))
                if zh is None:
                    info = resolve(names, str(path))
                    zh = info.get("zh") or humanize(code)
                    en = info.get("en") or humanize(code)
                    if zh.startswith("Calendar"):
                        zh = humanize(code)
                prizes.append({"zh": zh, "en": en})
            elif kind == "CET_UPGRADE":
                zh, en = C.CALENDAR_UPGRADES.get(code, (humanize(code), humanize(code)))
                prizes.append({"zh": f"覆盖：{zh}", "en": f"Override: {en}"})
        if todos or prizes:
            days.append({"day": int(entry.get("day") or 0), "todos": todos, "prizes": prizes})
    days.sort(key=lambda d: d["day"])
    return {
        "state": "active" if (start and now >= start and (not end or now < end)) else "waiting",
        "start": iso(start),
        "end": iso(end),
        "days": days,
    }


def _arcane_stats() -> dict:
    """赋能最高等级的官方说明（中文 / 英文各一份）。"""
    out = {"zh": {}, "en": {}}
    for lang in ("zh", "en"):
        path = f"data/cache/{lang}_ExportRelicArcane_{lang}.json"
        try:
            data = json.load(open(path, encoding="utf-8"))
        except Exception:
            continue
        for it in data.get("ExportRelicArcane") or []:
            name, levels = it.get("name"), it.get("levelStats")
            if not name or not levels:
                continue
            stats = levels[-1].get("stats") or []
            parts = []
            for chunk in stats:
                for line in re.split(r"\r\n|\n", chunk):
                    line = line.strip()
                    if line and "复活次数" not in line:
                        parts.append(line)
            text = ""
            for part in parts:
                part = re.sub(r"<[^>]+>", "", part).strip()
                if not text:
                    text = part
                elif text.endswith("："):
                    text += part
                else:
                    text += "；" + part
            text = re.sub(r"\s{2,}", " ", text).strip()
            if text:
                out[lang][name] = text
    return out


def build_descents(names: dict, world: dict, now: int) -> dict:
    """沉沦之地：本周的层数安排 + 每周奖励结构。"""
    weeks = []
    for row in world.get("Descents") or []:
        start, end = ts(row.get("Activation")), ts(row.get("Expiry"))
        weeks.append({
            "start": iso(start),
            "end": iso(end),
            "current": bool(start and now >= start and (not end or now < end)),
            "layers": len(row.get("Challenges") or []),
        })
    weeks.sort(key=lambda w: w["start"] or "")
    arcanes = [
        {"zh": zh, "en": en, "eff_zh": eff_zh, "eff_en": eff_en}
        for zh, en, eff_zh, eff_en in C.DESCENDIA_ARCANES
    ]
    cur = next((w for w in weeks if w["current"]), None)
    week_key = (cur["start"] or "")[:10] if cur else ""
    picks = C.DESCENT_ARCANES_WEEK.get(week_key, {})
    rewards = {}
    stats = _arcane_stats()
    for mode, rows in C.DESCENT_REWARDS.items():
        out = []
        table = picks.get(mode) or {}
        for zh, en, title_zh, title_en, items_zh, items_en in rows:
            floor = 0
            hit = re.search(r"第 (\d+) 层", zh)
            if hit:
                floor = int(hit.group(1))
            pick = table.get(floor)
            items = [
                {"zh": a, "en": b, "note_zh": "", "note_en": ""}
                for a, b in zip(items_zh, items_en)
            ]
            if pick:
                name_zh, name_en = pick
                note_zh = stats["zh"].get(name_zh, "")
                note_en = stats["en"].get(name_en, "")
                if floor == 20:
                    name_zh, name_en = f"{name_zh} ×3", f"3x {name_en}"
                items = [{"zh": name_zh, "en": name_en, "note_zh": note_zh, "note_en": note_en}]
            out.append({
                "layers": zh, "layers_en": en, "title": title_zh, "title_en": title_en,
                "items": items,
            })
        rewards[mode] = out
    return {"weeks": weeks, "rewards": rewards, "week": week_key}



def build_sortie(names: dict, world: dict, rewards: list[dict]) -> dict | None:
    sorties = world.get("Sorties") or []
    if not sorties:
        return None
    sortie = sorties[0]
    boss_code = str(sortie.get("Boss") or "")
    boss_zh, boss_en = C.SORTIE_BOSSES.get(boss_code, (boss_code.replace("SORTIE_BOSS_", ""), boss_code.replace("SORTIE_BOSS_", "").title()))
    missions = []
    for variant in sortie.get("Variants") or []:
        mod = str(variant.get("modifierType") or "")
        mod_zh, mod_en = C.SORTIE_MODIFIERS.get(mod, (mod.replace("SORTIE_MODIFIER_", ""), mod.replace("SORTIE_MODIFIER_", "").title()))
        missions.append({
            "type": mission_type(str(variant.get("missionType") or "")),
            "node": node_name(names, str(variant.get("node") or "")),
            "modifier": {"zh": mod_zh, "en": mod_en},
        })
    tiers: dict[int, list[dict]] = {}
    for row in rewards:
        tier = int(row.get("tier") or 0)
        name = resolve(names, str(row.get("rewardName") or ""))
        if name.get("zh") and name["zh"] == name.get("en"):
            zh = C.SORTIE_REWARD_ZH.get(name["zh"])
            if zh:
                name["zh"] = zh
        tiers.setdefault(tier, []).append({
            **name,
            "rarity": str(row.get("rarity") or ""),
            "probability": round(float(row.get("probability") or 0) * 100, 2),
            "count": int(row.get("itemCount") or 1),
        })
    for tier in tiers:
        tiers[tier].sort(key=lambda r: -r["probability"])
    return {
        "boss": {"zh": boss_zh, "en": boss_en},
        "start": iso(ts(sortie.get("Activation"))),
        "end": iso(ts(sortie.get("Expiry"))),
        "missions": missions,
        "rewards": {str(k): v[:12] for k, v in sorted(tiers.items())},
    }


def build_alerts(names: dict, world: dict) -> list[dict]:
    out = []
    for alert in world.get("Alerts") or []:
        info = alert.get("MissionInfo") or {}
        reward = info.get("missionReward") or {}
        out.append({
            "type": mission_type(str(info.get("missionType") or "")),
            "node": node_name(names, str(info.get("location") or "")),
            "faction": faction(str(info.get("faction") or "")),
            "levels": [int(info.get("minEnemyLevel") or 0), int(info.get("maxEnemyLevel") or 0)],
            "credits": int(reward.get("credits") or 0),
            "items": _reward_items(names, reward),
            "end": iso(ts(alert.get("Expiry"))),
        })
    return out


def build_invasions(names: dict, world: dict) -> list[dict]:
    out = []
    for inv in world.get("Invasions") or []:
        goal = int(inv.get("Goal") or 0) or 1
        count = abs(int(inv.get("Count") or 0))
        out.append({
            "node": node_name(names, str(inv.get("Node") or "")),
            "attacker": faction(str(inv.get("Faction") or "")),
            "defender": faction(str(inv.get("DefenderFaction") or "")),
            "progress": min(100.0, round(count / goal * 100, 1)),
            "completed": bool(inv.get("Completed")),
            "attacker_reward": _reward_items(names, inv.get("AttackerReward")),
            "defender_reward": _reward_items(names, inv.get("DefenderReward")),
        })
    out.sort(key=lambda r: (r["completed"], -r["progress"]))
    return out


def build_voidstorms(names: dict, world: dict) -> list[dict]:
    out = []
    for storm in world.get("VoidStorms") or []:
        out.append({
            "node": node_name(names, str(storm.get("Node") or "")),
            "tier": str(storm.get("ActiveMissionTier") or ""),
            "end": iso(ts(storm.get("Expiry"))),
        })
    return out


def build_syndicates(names: dict, world: dict) -> list[dict]:
    out = []
    for mission in world.get("SyndicateMissions") or []:
        tag = str(mission.get("Tag") or "")
        zh, en = syndicate_name(tag)
        nodes = [node_name(names, str(n)) for n in mission.get("Nodes") or []]
        if not nodes:
            # 本周没有任务的集团不占版面
            continue
        out.append({
            "tag": tag,
            "name": {"zh": zh, "en": en},
            "nodes": nodes,
            "end": iso(ts(mission.get("Expiry"))),
        })
    out.sort(key=lambda item: (-len(item["nodes"]), item["name"]["en"]))
    return out


def build_snapshot(world: dict, names: dict, rewards: list[dict]) -> dict:
    now = int(world.get("Time") or 0) or int(datetime.now(tz=timezone.utc).timestamp())
    baro = build_baro(names, world, now)
    varzia = build_varzia(names, world, now)
    return {
        "meta": {
            "generated_at": datetime.now(tz=timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M"),
            "server_time": std_now(world),
            "now_epoch": now,
            "build_label": world.get("BuildLabel") or "",
            "version": world.get("Version") or 0,
            "source": "Digital Extremes 官方 worldState",
            "worldstate_url": C.WORLDSTATE_URL,
            "project_url": C.PROJECT_URL,
            "counts": {
                "baro_items": len(baro.get("items") or []),
                "varzia_items": len(varzia.get("items") or []),
                "alerts": len(world.get("Alerts") or []),
                "invasions": len(world.get("Invasions") or []),
                "voidstorms": len(world.get("VoidStorms") or []),
            },
        },
        "baro": baro,
        "varzia": varzia,
        "darvo": build_darvo(names, world, now),
        "sortie": build_sortie(names, world, rewards),
        "archon": build_archon(names, world, now),
        "calendar": build_calendar(names, world, now),
        "descent": build_descents(names, world, now),
        "alerts": build_alerts(names, world),
        "invasions": build_invasions(names, world),
        "voidstorms": build_voidstorms(names, world),
        "syndicates": build_syndicates(names, world),
    }


def std_now(world: dict) -> str:
    return iso(int(world.get("Time") or 0)) or ""
