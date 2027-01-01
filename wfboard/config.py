"""配置：官方数据源、词表、路径。

本项目的所有数据都来自 Digital Extremes 自己的公开接口：
  * https://api.warframe.com/cdn/worldState.php       官方动态数据（商人、突击、入侵等）
  * https://origin.warframe.com/PublicExport/...      官方导出数据（物品名、节点名、奖励池）
不抓取任何第三方站点。
"""

from __future__ import annotations

from pathlib import Path

# ---------------- 路径 ----------------
PKG_DIR = Path(__file__).resolve().parent
ROOT_DIR = PKG_DIR.parent
DATA_DIR = ROOT_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"
NAMES_FILE = DATA_DIR / "names.json"
SNAPSHOT_FILE = DATA_DIR / "snapshot.json"
MARKET_DATASET_FILE = DATA_DIR / "market_dataset.json"
EXPORT_CSV = DATA_DIR / "商人库存.csv"

SITE_FILE = ROOT_DIR / "打开看板.html"
SITE_TEMPLATE = PKG_DIR / "site_template.html"

# ---------------- 官方接口 ----------------
WORLDSTATE_URL = "https://api.warframe.com/cdn/worldState.php"
# 导出表索引有两个同源域名，任一可用即可（单个域名偶发 403 时自动换另一个）
INDEX_URLS = (
    "https://origin.warframe.com/PublicExport/index_{lang}.txt.lzma",
    "https://content.warframe.com/PublicExport/index_{lang}.txt.lzma",
)
MANIFEST_BASE = "https://content.warframe.com/PublicExport/Manifest/"
UA = "WarframeClient/1.0"          # 官方导出必须用它，浏览器 UA 会被 403

PROJECT_URL = "https://github.com/zhuazhuawa"

CACHE_HOURS = 6
EXPORT_CACHE_HOURS = 20
TIMEOUT = 60
RETRIES = 3

# ---------------- 社区节点对照表 ----------------
# 官方 Public Export 的 ExportRegions 未收录航道战节点（CrewBattleNode*），
# 用社区维护的中英文节点表补齐名称与所属比邻星域。
COMMUNITY_DATA_BASE = "https://raw.githubusercontent.com/WFCD/warframe-worldstate-data/master/data"
COMMUNITY_NODES_URLS = {
    "zh": f"{COMMUNITY_DATA_BASE}/zh/solNodes.json",
    "en": f"{COMMUNITY_DATA_BASE}/solNodes.json",
}
COMMUNITY_CACHE_HOURS = 20

# ---------------- 社区行情（可选模块） ----------------
# 官方数据不含物品价格，只能取社区站 warframe.market 的公开成交统计。
# 遵守其公开规则：每秒不超过 3 个请求、带可识别 UA、本地缓存 20 小时。
MARKET_BASE = "https://api.warframe.market"
MARKET_CATALOG_URL = f"{MARKET_BASE}/v2/items"
MARKET_STATS_URL = f"{MARKET_BASE}/v1/items/{{slug}}/statistics"
MARKET_UA = "warframe-data-board/1.0 (+https://github.com/zhuazhuawa)"
MARKET_HEADERS = {
    "User-Agent": MARKET_UA,
    "Accept": "application/json",
    "Language": "zh-hans",
}
MARKET_RPS = 3.0
MARKET_WORKERS = 12
MARKET_CACHE_HOURS = 20
MARKET_KEEP_DAYS = 90
MARKET_MIN_VOLUME_DEFAULT = 5
MARKET_MIN_VOLUME_OPTIONS = [0, 5, 20, 100, 500, 1000]

MARKET_CATEGORY_LABELS = {
    "prime_set": ("Prime 套装", "Prime Sets"),
    "prime_part": ("Prime 部件", "Prime Parts"),
    "mod": ("MOD", "Mods"),
    "arcane": ("赋能", "Arcanes"),
    "relic": ("遗物", "Relics"),
    "fish": ("鱼获/材料", "Fish & Resources"),
    "misc": ("其他", "Others"),
}

# ---------------- 词表 ----------------
# 官方 worldState 里只给代码，中文/英文名字要自己配
MISSION_TYPES = {
    "MT_ALCHEMY": ("炼金", "Alchemy"),
    "MT_ARTIFACT": ("神器防御", "Artifact Defense"),
    "MT_ASSASSINATION": ("刺杀", "Assassination"),
    "MT_ASSAULT": ("突袭", "Assault"),
    "MT_CAPTURE": ("捕获", "Capture"),
    "MT_CONVOY_DEFENSE": ("护送防御", "Convoy Defense"),
    "MT_DEFENSE": ("防御", "Defense"),
    "MT_ENDLESS_CAPTURE": ("无尽捕获", "Endless Capture"),
    "MT_EXCAVATION": ("挖掘", "Excavation"),
    "MT_EXTERMINATION": ("歼灭", "Extermination"),
    "MT_HIVE": ("蜂巢", "Hive"),
    "MT_INTEL": ("情报", "Intel"),
    "MT_INTERCEPTION": ("中断", "Interception"),
    "MT_MOBILE_DEFENSE": ("移动防御", "Mobile Defense"),
    "MT_RESCUE": ("救援", "Rescue"),
    "MT_SABOTAGE": ("破坏", "Sabotage"),
    "MT_SURVIVAL": ("生存", "Survival"),
    "MT_TERRITORY": ("领地争夺", "Territory"),
    "MT_VOID_CASCADE": ("虚空洪流", "Void Cascade"),
    "MT_VOID_FLOOD": ("虚空泛滥", "Void Flood"),
    "MT_ASCENSION": ("升天", "Ascension"),
    "MT_DUVIRI": ("双衍悖论", "Duviri"),
    "MT_CORPUS_SURVIVAL": ("科普斯生存", "Corpus Survival"),
}

FACTIONS = {
    "FC_CORPUS": ("Corpus", "Corpus"),
    "FC_GRINEER": ("Grineer", "Grineer"),
    "FC_INFESTATION": ("Infestation", "Infestation"),
    "FC_OROKIN": ("Orokin", "Orokin"),
    "FC_NARMER": ("Narmer", "Narmer"),
    "FC_MITW": ("Man in the Wall", "Man in the Wall"),
    "FC_SCALDRA": ("Scaldra", "Scaldra"),
    "FC_TECHROT": ("Techrot", "Techrot"),
    "FC_DAZANNAH": ("Dazannah", "Dazannah"),
    "FC_TENNO": ("Tenno", "Tenno"),
    "FC_INFESTED": ("Infestation", "Infestation"),
}

SORTIE_BOSSES = {
    "SORTIE_BOSS_ALAD": ("阿拉德五世", "Alad V"),
    "SORTIE_BOSS_AMBULAS": ("阿姆布拉斯", "Ambulas"),
    "SORTIE_BOSS_CORRUPTED_VOR": ("被腐化的 Vor", "Corrupted Vor"),
    "SORTIE_BOSS_HEK": ("瓦伊·赫克", "Vay Hek"),
    "SORTIE_BOSS_HUNHARUS": ("洪哈鲁斯", "Hunhow's Fragment"),
    "SORTIE_BOSS_HUNHOW": ("洪豪", "Hunhow"),
    "SORTIE_BOSS_JACKAL": ("杰克尔", "Jackal"),
    "SORTIE_BOSS_KRIL": ("莱克·克里尔", "Lech Kril"),
    "SORTIE_BOSS_KELA": ("凯拉·德赛姆", "Kela De Thaym"),
    "SORTIE_BOSS_LEPHANTIS": ("雷凡提斯", "Lephantis"),
    "SORTIE_BOSS_NEF": ("内夫·安约", "Nef Anyo"),
    "SORTIE_BOSS_NIRA": ("妮拉", "Nira"),
    "SORTIE_BOSS_PHORID": ("弗瑞德", "Phorid"),
    "SORTIE_BOSS_RUK": ("鲁克将军", "Sargas Ruk"),
    "SORTIE_BOSS_RUK_TWIN": ("鲁克双王", "Twin Ruk"),
    "SORTIE_BOSS_TYL": ("泰勒·雷古尔", "Tyl Regor"),
    "SORTIE_BOSS_VAY_HEK": ("瓦伊·赫克", "Vay Hek"),
    "SORTIE_BOSS_VOR": ("Vor", "Vor"),
    "SORTIE_BOSS_ZAUHE": ("扎赫", "Zauhe"),
}

SORTIE_MODIFIERS = {
    "SORTIE_MODIFIER_ARMOR": ("强化护甲", "Enhanced Enemy Armor"),
    "SORTIE_MODIFIER_SHIELDS": ("强化护盾", "Enhanced Enemy Shields"),
    "SORTIE_MODIFIER_EXPLOSION": ("敌人自爆", "Exploding Enemies"),
    "SORTIE_MODIFIER_SLASH": ("物理强化", "Physical Enhancement"),
    "SORTIE_MODIFIER_IMPACT": ("冲击强化", "Impact Enhancement"),
    "SORTIE_MODIFIER_PUNCTURE": ("穿刺强化", "Puncture Enhancement"),
    "SORTIE_MODIFIER_RADIATION": ("辐射危害", "Radiation Hazard"),
    "SORTIE_MODIFIER_FIRE": ("热能危害", "Fire Hazard"),
    "SORTIE_MODIFIER_ICE": ("低温危害", "Cryogenic Leakage"),
    "SORTIE_MODIFIER_TOXIN": ("毒素危害", "Toxin Hazard"),
    "SORTIE_MODIFIER_ELECTRICITY": ("电磁异常", "Electrical Hazard"),
    "SORTIE_MODIFIER_MAGNETIC": ("磁力异常", "Magnetic Anomaly"),
    "SORTIE_MODIFIER_FREEZE": ("冻结危害", "Cryogenic Leakage"),
    "SORTIE_MODIFIER_ENERGY_DRAIN": ("能量吸取", "Energy Drain"),
    "SORTIE_MODIFIER_LOW_ENERGY": ("低能量", "Low Energy"),
    "SORTIE_MODIFIER_EXIMUS": ("精锐强化", "Eximus Stronghold"),
    "SORTIE_MODIFIER_NO_SHIELDS": ("无护盾", "No Shields"),
}

PLANETS = {
    "Earth": ("地球", "Earth"),
    "Venus": ("金星", "Venus"),
    "Mercury": ("水星", "Mercury"),
    "Mars": ("火星", "Mars"),
    "Phobos": ("火卫一", "Phobos"),
    "Ceres": ("谷神星", "Ceres"),
    "Jupiter": ("木星", "Jupiter"),
    "Europa": ("欧罗巴", "Europa"),
    "Saturn": ("土星", "Saturn"),
    "Uranus": ("天王星", "Uranus"),
    "Neptune": ("海王星", "Neptune"),
    "Pluto": ("冥王星", "Pluto"),
    "Eris": ("阎神星", "Eris"),
    "Sedna": ("赛德娜", "Sedna"),
    "Void": ("虚空", "Void"),
    "Lua": ("月球", "Lua"),
    "Deimos": ("火卫二", "Deimos"),
    "KuvaFortress": ("库瓦要塞", "Kuva Fortress"),
    "Zariman": ("扎里曼", "Zariman"),
    "Höllvania": ("霍瓦尼亚", "Höllvania"),
    "Hollvania": ("霍瓦尼亚", "Höllvania"),
}

# 执政官猎杀：boss → 源力石颜色
ARCHON_SHARDS = {
    "SORTIE_BOSS_AMAR": ("深红执政官源力石（红色）", "Crimson Archon Shard (red)"),
    "SORTIE_BOSS_NIRA": ("琥珀执政官源力石（黄色）", "Amber Archon Shard (yellow)"),
    "SORTIE_BOSS_BOREAL": ("蔚蓝执政官源力石（蓝色）", "Azure Archon Shard (blue)"),
}

# 突击奖励池里官方导出没有中文名的条目
SORTIE_REWARD_ZH = {
    "Rare Fusion Bundle": "稀有内融核心包",
    "Affinity Booster Store": "经验值加成（3 天）",
    "Resource Drop Chance Booster Store": "资源掉落几率加成（3 天）",
    "Mod Drop Chance Booster Store": "Mod 掉落几率加成（3 天）",
    "Orokin Reactor": "奥罗金反应堆",
    "Orokin Catalyst": "奥罗金催化剂",
    "Forma": "Forma",
}

# 1999 日历待办的数量要求（简单 / 中等 / 困难）
CALENDAR_TODO_COUNTS = {
    "Enemies": (250, 500, 1000),
    "EnemiesWithMelee": (75, 150, 300),
    "EnemiesWithAbilities": (150, 300, 500),
    "ScaldraEnemies": (75, 250, 500),
    "ScaldraEnemiesWithMelee": (75, 250, 500),
    "ScaldraEnemiesWithAbilities": (75, 250, 500),
    "TechrotEnemies": (250, 500, 750),
    "TechrotEnemiesWithMelee": (100, 200, 300),
    "TechrotEnemiesWithAbilities": (100, 200, 300),
}

# 1999 日历奖励代号 → 中文名
CALENDAR_REWARDS = {
    "ArchonCrystalCrimson": ("深红执政官源力石（红色）×1", "Crimson Archon Shard x1"),
    "ArchonCrystalAmber": ("琥珀执政官源力石（黄色）×1", "Amber Archon Shard x1"),
    "ArchonCrystalAzure": ("蔚蓝执政官源力石（蓝色）×1", "Azure Archon Shard x1"),
    "ArchonCrystalOrange": ("黄玉执政官源力石（橙色）×1", "Topaz Archon Shard x1"),
    "ArchonCrystalViolet": ("紫晶执政官源力石（紫色）×1", "Violet Archon Shard x1"),
    "ArchonCrystalEmerald": ("翡翠执政官源力石（绿色）×1", "Emerald Archon Shard x1"),
    "Forma": ("Forma（成品）×1", "Forma (built) x1"),
    "FormaBlueprint": ("Forma 蓝图 ×1", "Forma Blueprint x1"),
    "FormaAuraBlueprint": ("全能 Forma 蓝图 ×1", "Aura Forma Blueprint x1"),
    "OrokinCatalystBlueprint": ("奥罗金催化剂蓝图 ×1", "Orokin Catalyst Blueprint x1"),
    "OrokinReactorBlueprint": ("奥罗金反应堆蓝图 ×1", "Orokin Reactor Blueprint x1"),
    "WeaponMeleeArcaneUnlocker": ("近战武器赋能槽连接器（成品）×1", "Melee Arcane Adapter (built) x1"),
    "WeaponPrimaryArcaneUnlocker": ("主要武器赋能槽连接器（成品）×1", "Primary Arcane Adapter (built) x1"),
    "WeaponSecondaryArcaneUnlocker": ("次要武器赋能槽连接器（成品）×1", "Secondary Arcane Adapter (built) x1"),
    "AmpArcaneUnlocker": ("增幅器赋能槽连接器（成品）×1", "Amp Arcane Adapter (built) x1"),
    "WarframeExilusAdapter": ("战甲扩展槽连接器（成品）×1", "Warframe Exilus Adapter (built) x1"),
    "WeaponExilusAdapter": ("武器扩展槽连接器（成品）×1", "Weapon Exilus Adapter (built) x1"),
    "CalendarArtifactPack": ("赋能包（随机 1999 赋能 ×1）", "Arcane Pack (1 random 1999 Arcane)"),
    "CalendarMajorArtifactPack": ("高级赋能包（随机 1999 赋能 ×2）", "Major Arcane Pack (2 random 1999 Arcanes)"),
    "CalendarRivenPack": ("裂罅 Mod ×1", "Riven Mod x1"),
    "CalendarVosforPack": ("荧尘 ×200", "Vosfor x200"),
    "CalendarKuvaPack": ("赤毒 ×6,000", "Kuva x6,000"),
    "CircuitSilverSteelPathFusionBundle": ("内融核心 ×6,000", "Endo x6,000"),
    "ArcaneBellicose": ("赋能·好战", "Arcane Bellicose"),
    "ArcaneTruculence": ("赋能·凶暴", "Arcane Truculence"),
    "ArcaneImpetus": ("赋能·激励", "Arcane Impetus"),
    "ArcaneCrepuscular": ("赋能·暮光", "Arcane Crepuscular"),
    "ArcaneCamisado": ("赋能·突袭", "Arcane Camisado"),
    "PrimaryCrux": ("主要·核心", "Primary Crux"),
    "SecondaryEnervate": ("次要·削弱", "Secondary Enervate"),
    "MeleeDoughty": ("近战·勇武", "Melee Doughty"),
}

# 1999 日历覆盖（Hex Overrides）代号 → 中文名
CALENDAR_UPGRADES = {
    "EnergyOrbToAbilityRange": ("能量球转化为技能范围", "Energy Orb to Ability Range"),
    "EnergyRestoration": ("能量恢复", "Energy Restoration"),
    "ExplodingHealthOrbs": ("生命球爆炸", "Exploding Health Orbs"),
    "MeleeAttackSpeed": ("近战攻击速度", "Melee Attack Speed"),
    "OvershieldCap": ("额外护盾上限", "Overshield Cap"),
    "RadiationProcOnTakeDamage": ("受击触发辐射异常", "Radiation Proc on Damage"),
    "SharedFreeAbilityEveryXCasts": ("每若干次施法共享免费技能", "Shared Free Ability per Casts"),
    "SpeedBuffsWhenAirborne": ("空中移速增益", "Speed Buffs while Airborne"),
}

# 沉沦之地专属赋能（最高等级数据，官方更新 41 说明）
DESCENDIA_ARCANES = [
    ("赋能·专注", "Arcane Focus", "施放技能时：持续时间 +60%，持续 3 秒。", "On cast: +60% Ability Duration for 3s."),
    ("赋能·规避", "Arcane Evade", "翻滚穿过敌人可窃取其 50% 护甲，持续 15 秒。", "Rolling through enemies steals 50% of their armour for 15s."),
    ("赋能·精湛", "Arcane Expertise", "100% 的技能强度加成同时作用于最大护盾。", "100% of Ability Strength also applies to max shields."),
    ("赋能·坚韧", "Arcane Tenacity", "移除全部护盾；护甲高于 700 时，每秒受到的伤害不超过 500。", "Removes all shields; with armour above 700, damage taken per second is capped at 500."),
    ("主要·堡垒", "Primary Bulwark", "护甲值超过 1000 后，每点护甲 +1% 伤害，最高 +500%。", "+1% damage per armour point above 1000, up to +500%."),
    ("主要·衰弱", "Primary Debilitate", "敌人叠满 10 层复合异常状态后，再次施加相同异常状态有 100% 几率附加其组成的基础异常状态之一。", "On a 10-stack combined status, reapplying it has a 100% chance to add one of its base statuses."),
    ("主要·过载", "Primary Overload", "能量达到 90% 以上时：按最大能量的 35% 转化为多重射击，上限 100%。", "At 90%+ energy: gain 35% of max energy as Multishot, capped at 100%."),
    ("次要·照射", "Secondary Irradiate", "命中受 10 层辐射影响的敌人时：对 7 米内敌人造成 180% 命中伤害。", "Hitting a target with 10 Radiation stacks deals 180% hit damage within 7m."),
    ("近战·疾驰", "Melee Sprint", "对被冰冻的敌人造成 2.5 倍近战伤害；翻滚时冰冻 5.5 米内敌人，冷却 2 秒。", "2.5x melee damage to frozen enemies; rolling freezes enemies within 5.5m, 2s cooldown."),
]

# 沉沦之地每周奖励结构（官方更新 41 说明）
DESCENT_REWARDS = {
    "normal": [
        ("第 2 / 4 / 9 / 11 / 16 / 18 层", "Layers 2 / 4 / 9 / 11 / 16 / 18", "普通奖励",
         "Common", ["3 × 10,000 现金", "2,500 内融核心", "50 荧尘", "40 热火核", "5 怒火核"],
         ["3x 10,000 Credit Cache", "2,500 Endo", "50 Vosfor", "40 Ignia", "5 Maphica"]),
        ("第 6 层", "Layer 6", "夜灵赋能", "Eidolon Arcane",
         ["夜灵赋能 ×1"], ["1x Eidolon Arcane"]),
        ("第 13 层", "Layer 13", "夜灵赋能", "Eidolon Arcane",
         ["夜灵赋能 ×1"], ["1x Eidolon Arcane"]),
        ("第 20 层", "Layer 20", "夜灵赋能", "Eidolon Arcane",
         ["夜灵赋能 ×3（同种 3 份）"], ["3x the same Eidolon Arcane"]),
        ("第 21 层", "Layer 21", "稀有奖励", "Rare",
         ["Forma 蓝图", "主要武器赋能槽连接器", "次要武器赋能槽连接器", "近战武器赋能槽连接器", "增幅器赋能槽连接器"],
         ["Forma Blueprint", "Primary / Secondary / Melee / Amp Arcane Adapter"]),
    ],
    "steel": [
        ("第 2 / 9 / 16 层", "Layers 2 / 9 / 16", "普通奖励", "Common",
         ["250 热火核", "15 怒火核"], ["250 Ignia", "15 Maphica"]),
        ("第 4 / 11 层", "Layers 4 / 11", "罕见奖励", "Uncommon",
         ["Forma 蓝图", "裂罅 Mod（近战 / 手枪 / 步枪 / 霰弹枪 / Zaw / 组合枪）",
          "主要 / 次要 / 近战武器 / 增幅器赋能槽连接器", "3 天经验、资源、Mod 掉落几率加成"],
         ["Forma Blueprint", "Riven Mods", "Arcane Adapters", "3-Day Boosters"]),
        ("第 6 层", "Layer 6", "专属赋能", "Exclusive Arcane",
         ["沉沦之地专属赋能 ×1"], ["1x Descendia Arcane"]),
        ("第 13 层", "Layer 13", "专属赋能", "Exclusive Arcane",
         ["沉沦之地专属赋能 ×1"], ["1x Descendia Arcane"]),
        ("第 18 层", "Layer 18", "钢铁精华", "Steel Essence", ["25 钢铁精华"], ["25 Steel Essence"]),
        ("第 20 层", "Layer 20", "专属赋能", "Exclusive Arcane",
         ["沉沦之地专属赋能 ×3（同种 3 份）"], ["3x the same Descendia Arcane"]),
        ("第 21 层", "Layer 21", "稀有奖励", "Rare",
         ["奥罗金催化剂蓝图", "奥罗金反应堆蓝图", "全能 Forma 蓝图", "夜灵晶体蓝图（五大学派之一）"],
         ["Orokin Catalyst / Reactor Blueprint", "Omni Forma Blueprint", "Focus Lens Blueprint"]),
    ],
}

# 沉沦之地每周的赋能奖励（键为周起始日期，周一为周起点；数值为该层固定奖励）
DESCENT_ARCANES_WEEK = {
    "2026-12-28": {
        "normal": {6: ("赋能·神盾", "Arcane Aegis"),
                   13: ("赋能·抗毒", "Arcane Antitoxin"),
                   20: ("赋能·狂怒", "Arcane Rage")},
        "steel": {6: ("主要·衰变", "Primary Debilitate"),
                  13: ("主要·过载", "Primary Overcharge"),
                  20: ("赋能·专注", "Arcane Concentration")},
    },
}

# 深潜爬塔（Descent / DevilTower）的任务类型代号
DESCENT_TYPES = {
    "DT_ALCHEMY": ("炼金", "Alchemy"),
    "DT_BOSS": ("首领战", "Boss"),
    "DT_BREAK_TARGETS": ("破坏目标", "Break Targets"),
    "DT_CAPTURE": ("捕获", "Capture"),
    "DT_COLLECTION": ("收集", "Collection"),
    "DT_DEFENSE": ("防御", "Defense"),
    "DT_EXCAVATION": ("挖掘", "Excavation"),
    "DT_EXTERMINATE": ("歼灭", "Exterminate"),
    "DT_INFESTED_SALVAGE": ("感染体回收", "Infested Salvage"),
    "DT_INTERCEPTION": ("拦截", "Interception"),
    "DT_LOOT": ("拾取", "Loot"),
    "DT_LOOT_CREATURES": ("活体拾取", "Loot Creatures"),
    "DT_MIMICS": ("拟态", "Mimics"),
    "DT_PRESURE_GAUGE": ("压力表", "Pressure Gauge"),
    "DT_PROTOFRAME": ("原形对话", "Protoframe"),
    "DT_RACE": ("竞速", "Race"),
    "DT_SABOTAGE_DEFENSE": ("破坏防御", "Sabotage Defense"),
    "DT_SABOTAGE_HIVE": ("蜂巢破坏", "Sabotage Hive"),
    "DT_SHRINE_DEFENSE": ("神龛防御", "Shrine Defense"),
    "DT_UNIQUE": ("特殊", "Unique"),
}

# 中继站：worldState 只给 PlutoHUB / TradeHUB1 这种短标签
SPECIAL_NODES = {
    "TradeHUB1": ("玛鲁的集市", "Maroo's Bazaar"),
    "TradeHUB2": ("玛鲁的集市", "Maroo's Bazaar"),
    "PlutoHUB": ("冥王星中继站", "Pluto Relay"),
    "Cetus": ("希图斯", "Cetus"),
    "CetusHub4": ("希图斯", "Cetus"),
}
