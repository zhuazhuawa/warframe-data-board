# Warframe 数据看板 / Warframe Data Board

一个完全离线的单文件看板：抓取《Warframe》官方公开数据与社区成交行情，生成一份可直接双击打开的 HTML。
A fully offline, single-file dashboard that collects Warframe's public data and community trade statistics, then renders one HTML file you can open by double-clicking.

---

## 中文

### 一、项目概览

看板每次生成都是一份本地快照：打开时不联网，倒计时按本机时钟走动。界面提供中文与英文切换，默认中文。

四个页签：

| 页签 | 内容 |
| --- | --- |
| 商人在卖什么 | 虚空商人 Baro 的位置与库存（杜卡德价格）、Prime 宝库（Varzia）、每日特惠（Darvo） |
| 今天打什么 | 每日突击（关卡、强化、中文奖励池与掉率）、本周执政官猎杀（目标、三关、源力石颜色、Tau 化概率）、1999 日历（逐日待办数量与奖励）、沉沦之地每周奖励、警报、入侵 |
| 本周轮换 | 虚空风暴清单、集团任务 |
| 物品行情 | 全部可交易物品的成交中位价、涨跌幅、区间、成交量与逐日走势 |

### 二、运行环境

- Python 3.9 或更高版本，仅使用标准库，无需 pip 安装任何依赖，也无需虚拟环境。
- 浏览器使用本机默认浏览器即可；图表库已内置于项目中，不依赖网络 CDN。

### 三、快速开始

1. 双击 `一键更新.cmd`，等待窗口输出完成提示。
2. 双击 `打开看板.html` 查看。页面为生成时的快照，更新数据后按 F5 刷新即可。

命令行方式：

```bash
python -m wfboard all              # 抓取 + 生成 + 导出，一条命令跑完
python -m wfboard all --force      # 忽略本地缓存，全部重新抓取
python -m wfboard all --skip-market   # 只更新官方数据，跳过社区行情
python -m wfboard fetch|build|site|market|export   # 分步执行
```

抓取过程中，控制台按环节显示文本进度条，包含完成比例、已处理数量、当前文件或物品与预计剩余时间：

```
导出表  [===========>            ]  50%  15/30  ExportWeapons_zh.json  剩余约 15 秒
```

进度条在交互式终端里原地刷新；输出被重定向到文件时改为按里程碑打印整行，便于留档。

### 四、数据来源

| 类别 | 来源 |
| --- | --- |
| 官方动态（商人、突击、警报、入侵、虚空风暴、集团、1999 日历、沉沦之地） | `https://api.warframe.com/cdn/worldState.php` |
| 物品名、节点名、奖励池、奖励掉率 | 官方 Public Export 导出表（中文与英文各一份） |
| 航道战节点名 | 官方 Public Export 未收录航道战节点，节点名与所属比邻星域取自社区维护的节点对照表（`WFCD/warframe-worldstate-data` 的 `solNodes` 中英文版本） |
| 成交行情 | warframe.market 公开统计接口，中文物品名取自其公开目录 |

行情抓取遵守以下限制：请求限速（默认 3 次/秒，并发 12）、携带可识别 User-Agent、本地缓存 20 小时、成交记录保留 90 天。上述参数可在 `wfboard/config.py` 中调整。

### 五、口径说明

- **执政官猎杀**：每周一轮、三关连打，通关固定获得 1 个执政官源力石，20% 概率为 Tau 化版本。源力石颜色与本周执政官绑定：Amar 深红、Nira 琥珀、Boreal 蔚蓝。
- **1999 日历**：按游戏内日历天数排列，逐日列出具数量要求的待办与奖励；奖励统一给出中文名、份数与颜色等具体信息。
- **沉沦之地**：每周 21 重炼狱，每两重结算一次奖励，第 21 重另计稀有奖励。第 6 / 13 / 20 重的赋能奖励按周固定，看板直接给出当周赋能名称、份数及最高等级效果；其余楼层按奖励范围列出。
- **突击奖励池**：官方奖励名逐条译为中文，掉率沿用官方公布的百分比。
- **虚空风暴**：逐条列出当前航道战裂隙，节点名后标注所属比邻星域，并标明裂隙等级与剩余时间。
- **集团任务**：只列本周确有任务节点的集团，名称采用游戏内中文译名（均衡仲裁者、中枢苏达、钢铁防线、佩兰数列、血色面纱、新世间等）。
- **MOD 与赋能**：按零级与最高等级分别统计，行情页可筛「全部等级 / 只看零级 / 只看满级」。
- **中位价**：按成交量加权的近期成交中位价，比挂单价更接近真实成交；成交笔数偏少的物品波动较大，不宜作为定价依据。
- **行情筛选**：支持全部价格、低于此价（快捷 ≤10 / ≤20 / ≤50，默认 10）、高于此价（快捷 ≥50 / ≥100 / ≥500，默认 50）与自定义价格区间（快捷 10–50 / 50–100 / 100–500）；无可比价格的物品不参与价格筛选。点击任一物品进入单品走势，左上角可返回列表，筛选条件与滚动位置保留。

### 六、目录结构

```
打开看板.html        生成好的看板，可直接分发
README.md            项目说明（中英双语）
LICENSE              许可与版权声明
.gitignore           版本库忽略规则
一键更新.cmd         双击更新（Windows）
update.ps1           一键更新实际调用的脚本
使用说明.txt         面向使用者的说明
wfboard/             抓取、整理与生成看板的程序
  config.py          接口地址、限速、词表与周常文案
  fetch.py           官方数据与导出表抓取、名称索引
  progress.py        控制台进度条
  market.py          社区行情抓取与数据集构建
  build.py           快照构建（页面渲染前的数据整理）
  site.py            看板渲染
  site_template.html 页面模板（含中英双语文案与图表逻辑）
  vendor/            内置图表库
data/                抓取结果与本地缓存（不纳入版本库）
```

### 七、已知限制

- 页面为快照，数据新鲜度取决于最近一次更新的时间，页首会标出生成时间与游戏版本。
- 周常内容（如沉沦之地当周赋能）按周轮换，需要随周次补充对应数据；未收录的周次仅展示奖励范围。
- 社区行情为玩家成交统计，包含异常挂单与撤单影响，仅作参考。

### 八、许可与声明

版权所有 © 2027 hi12315（https://github.com/zhuazhuawa）。保留所有权利。

本项目采用 **PolyForm Noncommercial License 1.0.0**：允许个人学习、研究、娱乐与自用，以及非商业组织（教育、公益、科研、公共机构）使用；**仅供个人学习与研究使用，严禁任何形式的商业用途**，包括销售、付费服务、广告变现或以营利为目的的分发。完整条款见 `LICENSE`。

未采用 MIT 等宽松许可，因此不授予商业使用权利；如需商业授权，请与作者联系。

**署名要求**：在任何修改、派生作品或其他形式的分发中，必须在适当的位置明确注明原作者 hi12315 及其贡献，并保留本版权声明与许可说明；不得以任何方式暗示原作者为你的修改或分发提供担保或背书。

第三方组件：`wfboard/vendor/echarts.min.js` 为 Apache ECharts，遵循 Apache License 2.0，其许可条款不受本项目影响。

本项目为玩家自制工具，与 Digital Extremes 无关联；《Warframe》及相关名称、素材版权归 Digital Extremes 所有。数据来源于公开接口，请遵守各接口的使用条款，避免高频请求。

---

## English

### Overview

Each build produces a local snapshot: the page does not access the network when opened, and countdowns follow the local clock. The interface switches between Chinese and English and defaults to Chinese.

Four tabs:

| Tab | Contents |
| --- | --- |
| Vendors | Void Trader Baro's location and stock with ducat prices, Prime Vault (Varzia), daily deal (Darvo) |
| Today | Daily Sortie (missions, modifiers, localized reward pool with drop rates), weekly Archon Hunt (target, three missions, shard colour, Tauforged chance), 1999 Calendar (per-day objectives with counts and rewards), Descendia weekly rewards, alerts, invasions |
| This week | Void storm list, syndicate missions |
| Prices | Median trade prices, 7/30-day change, range, volume and daily trend for every tradable item |

### Requirements

- Python 3.9 or newer. Standard library only: no pip packages, no virtual environment.
- Any modern browser. The charting library is bundled, so no CDN access is required.

### Quick start

1. Run `一键更新.cmd` and wait for the completion message.
2. Open `打开看板.html`. The page is a snapshot; refresh after each update.

Command line:

```bash
python -m wfboard all              # fetch, build, render and export in one pass
python -m wfboard all --force      # ignore local caches and refetch everything
python -m wfboard all --skip-market  # update official data only
python -m wfboard fetch|build|site|market|export   # run individual steps
```

Every fetching step prints a text progress bar with the completion ratio, processed count, current file or item and the estimated time left:

```
导出表  [===========>            ]  50%  15/30  ExportWeapons_zh.json  剩余约 15 秒
```

The bar refreshes in place on an interactive terminal; when output is redirected to a file it degrades to one line per milestone so logs stay readable.

### Data sources

| Category | Source |
| --- | --- |
| Live official data (vendors, sortie, alerts, invasions, void storms, syndicates, 1999 Calendar, Descendia) | `https://api.warframe.com/cdn/worldState.php` |
| Item names, node names, reward pools and drop chances | Official Public Export tables (Chinese and English) |
| Railjack node names | The official Public Export omits railjack nodes, so node names and their Proxima regions come from the community-maintained `solNodes` tables in `WFCD/warframe-worldstate-data`, in both Chinese and English |
| Trade statistics | warframe.market public statistics API; Chinese item names come from its public catalogue |

Market fetching is rate limited (3 requests per second, 12 workers by default), identifies itself with a descriptive User-Agent, caches responses for 20 hours and keeps 90 days of trade history. These values live in `wfboard/config.py`.

### Conventions

- **Archon Hunt**: one rotation per week across three missions; clearing it always grants one Archon Shard, with a 20% chance of a Tauforged version. The shard colour is tied to the boss: Amar crimson, Nira amber, Boreal azure.
- **1999 Calendar**: ordered by in-game calendar day, listing each day's objectives with their required counts and the corresponding rewards, all with Chinese names, quantities and colours where applicable.
- **Void Storms**: every active railjack fissure is listed with its node, the Proxima region it belongs to, its fissure tier and the remaining time.
- **Syndicate missions**: only syndicates that have mission nodes this week are shown, using the in-game Chinese names for the six main syndicates.
- **Descendia**: 21 layers per week, rewards settled every second layer, with an additional rare reward on layer 21. Layers 6, 13 and 20 grant arcanes that are fixed for the week; the board shows the exact arcane, its quantity and its max-rank effect. Remaining layers list the reward range.
- **Sortie reward pool**: official reward names are translated into Chinese; drop chances are the official percentages.
- **Mods and arcanes**: tracked separately at rank 0 and max rank; the prices tab filters by all ranks, unranked only or maxed only.
- **Median price**: volume-weighted median of recent trades, closer to actual settlements than listing prices. Items with low volume are volatile and should not be treated as a reference price.
- **Price filters**: all prices, below a value (quick values ≤10 / ≤20 / ≤50, default 10), above a value (quick values ≥50 / ≥100 / ≥500, default 50) and a custom range (quick values 10–50 / 50–100 / 100–500). Rows without a comparable price are excluded while a price filter is active. Clicking an item opens its price history; Back in the top-left corner returns to the list with filters and scroll position preserved.

### Repository layout

```
打开看板.html        Generated board, ready to share
README.md            Project description (Chinese and English)
LICENSE              Licence and copyright notice
.gitignore           Version-control ignore rules
一键更新.cmd         One-click updater (Windows)
update.ps1           Script invoked by the updater
使用说明.txt         End-user guide (Chinese)
wfboard/             Fetching, processing and rendering code
  config.py          Endpoints, rate limits, vocabulary and weekly copy
  fetch.py           Official data and export tables, name index
  progress.py        Console progress bar
  market.py          Market fetching and dataset construction
  build.py           Snapshot assembly
  site.py            Board rendering
  site_template.html Page template with bilingual copy and charts
  vendor/            Bundled charting library
data/                Fetched data and local caches (not versioned)
```

### Known limitations

- The page is a snapshot; freshness depends on the last update, and the header shows both the generation time and the game build.
- Weekly content such as Descendia arcanes rotates; a new week requires its data to be added, otherwise only the reward range is shown.
- Community statistics include cancelled and outlier listings and are indicative only.

### License and notice

Copyright (c) 2027 hi12315 (https://github.com/zhuazhuawa). All rights reserved.

This project is licensed under the **PolyForm Noncommercial License 1.0.0**: personal study, research, hobby use and use by noncommercial organizations are permitted. It is provided **for personal study and research only, and commercial use of any kind is strictly prohibited**, including resale, paid services, advertising monetisation or distribution for profit. See `LICENSE` for the full terms.

It is deliberately not released under a permissive licence such as MIT, so no commercial rights are granted. For commercial licensing, contact the author.

**Attribution**: any modification, derivative work or other form of distribution must clearly credit the original author hi12315 and their contribution in an appropriate place, and must retain this copyright and licence notice. You may not imply that the original author endorses or warrants your modification or distribution.

Third-party component: `wfboard/vendor/echarts.min.js` is Apache ECharts under the Apache License 2.0; its terms are unaffected by this project's licence.

A fan-made tool, not affiliated with Digital Extremes. Warframe and related names and assets are property of Digital Extremes. All data comes from public endpoints; respect each endpoint's terms and avoid aggressive request rates.
