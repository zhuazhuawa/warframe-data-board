"""命令行入口：python -m wfboard [fetch|build|site|export|all]"""

from __future__ import annotations

import argparse
import csv
import json

from . import build as B
from . import config as C
from . import fetch as F
from .progress import Bar, Step


def cmd_fetch(args) -> None:
    print("① 下载官方动态数据 worldState …")
    world = F.download_worldstate(force=args.force)
    stamp = world.get("Time")
    print(f"   服务器时间戳 {stamp}，游戏版本 {world.get('BuildLabel') or '未知'}")

    print("② 下载官方导出表（物品名 / 节点名 / 奖励池）…")
    bar = Bar("导出表", 0)
    exports = F.download_exports(
        force=args.force, bar=bar,
        warn=lambda msg: print(f"   {msg}"),
    )
    print(f"   中文 {len(exports.get('zh', {}))} 张，英文 {len(exports.get('en', {}))} 张")

    print("③ 生成名称索引 …")
    names = F.build_names(exports, force=args.force)
    with Step("节点表", 2) as nbar:
        names = F.augment_names_with_community(names, force=args.force, bar=nbar)
    print(f"   完整唯一名 {len(names['exact'])} 条 / 尾名 {len(names['tail'])} 条 / 节点 {len(names['nodes'])} 条")


def _load_rewards(exports: dict) -> list[dict]:
    path = exports.get("zh", {}).get("ExportSortieRewards_zh.json")
    if not path or not path.exists():
        return []
    try:
        return F._records(path)  # noqa: SLF001
    except json.JSONDecodeError:
        return []


def cmd_build(args) -> None:
    if args.offline:
        world = json.loads((C.DATA_DIR / "worldState.json").read_text(encoding="utf-8"))
    else:
        world = F.download_worldstate()
    names = F.augment_names_with_community(F.load_names())
    if args.offline:
        exports = {}
    else:
        exports = F.download_exports(bar=Bar("导出表", 0))
    rewards = _load_rewards(exports)
    snapshot = B.build_snapshot(world, names, rewards)
    if C.MARKET_DATASET_FILE.exists():
        try:
            snapshot["market"] = json.loads(C.MARKET_DATASET_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print("   行情缓存损坏，本次只看官方数据")
    C.DATA_DIR.mkdir(parents=True, exist_ok=True)
    C.SNAPSHOT_FILE.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")
    meta = snapshot["meta"]
    print(f"② 快照已生成：商人库存 {meta['counts']['baro_items']} 件，"
          f"宝库 {meta['counts']['varzia_items']} 件，警报 {meta['counts']['alerts']}，"
          f"入侵 {meta['counts']['invasions']}，虚空风暴 {meta['counts']['voidstorms']}，"
          f"行情 {len((snapshot.get('market') or {}).get('items') or [])} 项")


def cmd_market(args) -> None:
    from . import market as M

    print(f"③ 抓取社区成交行情（全部可交易物品，请求速率 {C.MARKET_RPS:g} 次/秒）…")
    catalog = M.fetch_catalog(force=args.force)
    print(f"   物品目录 {len(catalog)} 项")

    bar = Bar("成交统计", len(catalog))

    def progress(done: int, total: int, slug: str) -> None:
        bar.update(done, slug)

    records = M.fetch_all(force=args.force, on_progress=progress)
    bar.close()
    dataset = M.build_dataset(catalog, records)
    C.DATA_DIR.mkdir(parents=True, exist_ok=True)
    C.MARKET_DATASET_FILE.write_text(json.dumps(dataset, ensure_ascii=False), encoding="utf-8")
    print(f"   行情数据集：{len(dataset['items'])} 项有成交记录，"
          f"时间轴 {len(dataset['days'])} 天（{dataset['days'][0]} → {dataset['days'][-1]}）")


def cmd_site(args) -> None:
    from . import site as S

    path = S.render_site()
    print(f"③ 看板已生成：{path.name}（{path.stat().st_size / 1024:.0f} KB）")


def cmd_export(args) -> None:
    snapshot = json.loads(C.SNAPSHOT_FILE.read_text(encoding="utf-8"))
    rows = []
    for kind in ("baro", "varzia"):
        block = snapshot.get(kind) or {}
        for item in block.get("items") or []:
            rows.append([
                kind, item.get("en", ""), item.get("zh", ""),
                item.get("ducats", ""), item.get("credits", ""), item.get("aya", ""), item.get("count", ""),
            ])
    if not rows:
        print("   没有商人库存可导出")
        return
    with C.EXPORT_CSV.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["source", "name_en", "name_zh", "ducats", "credits", "regal_aya", "qty"])
        writer.writerows(rows)
    print(f"   导出：{C.EXPORT_CSV.name}（{len(rows)} 行）")


def cmd_all(args) -> None:
    try:
        cmd_fetch(args)
    except F.FetchError as exc:
        print(f"   官方数据下载未完成（{exc}），改用本地已有数据继续")
    if not getattr(args, "skip_market", False):
        try:
            cmd_market(args)
        except Exception as exc:  # noqa: BLE001
            print(f"   行情跳过（{exc}），本次只看官方数据")
    cmd_build(args)
    cmd_site(args)
    try:
        cmd_export(args)
    except Exception as exc:  # noqa: BLE001
        print(f"   导出跳过：{exc}")
    print("完成。双击项目根目录的「打开看板.html」即可查看。")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="wfboard", description="Warframe 官方动态看板")
    sub = parser.add_subparsers(dest="cmd")
    for name, func in (
        ("fetch", cmd_fetch),
        ("build", cmd_build),
        ("site", cmd_site),
        ("export", cmd_export),
        ("market", cmd_market),
        ("all", cmd_all),
    ):
        p = sub.add_parser(name)
        p.add_argument("--force", action="store_true", help="忽略本地缓存，强制重新下载")
        p.add_argument("--offline", action="store_true", help="只用本地缓存，不联网")
        p.add_argument("--skip-market", dest="skip_market", action="store_true", help="跳过社区行情，只更新官方数据")
        p.set_defaults(func=func)
    args = parser.parse_args(argv)
    if not args.cmd:
        parser.print_help()
        return 1
    try:
        args.func(args)
    except F.FetchError as exc:
        print(f"\n抓取失败：{exc}")
        print("可检查网络后重新运行；已下载的部分会保留在缓存里，下次续用。")
        return 1
    except KeyboardInterrupt:
        print("\n已中断。")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
