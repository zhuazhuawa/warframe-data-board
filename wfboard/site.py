"""把快照塞进单文件 HTML（行情数据存在时顺带内联 ECharts）。"""

from __future__ import annotations

import json
import re

from . import config as C


def _compact(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _echarts() -> str:
    path = C.PKG_DIR / "vendor" / "echarts.min.js"
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="ignore").replace("</", "<\\/")


def render_site(snapshot: dict | None = None) -> "C.Path":
    if snapshot is None:
        snapshot = json.loads(C.SNAPSHOT_FILE.read_text(encoding="utf-8"))
    template = C.SITE_TEMPLATE.read_text(encoding="utf-8")
    if "/*__DATA__*/" not in template:
        raise RuntimeError("模板里没有 /*__DATA__*/ 占位符")
    # JSON 里的 </script> 会把 script 标签提前闭合，先转义
    payload = _compact(snapshot).replace("</", "<\\/")
    html = template.replace("/*__DATA__*/", payload)
    html = html.replace("/*__ECHARTS__*/", _echarts())
    html = re.sub(r"\n{3,}", "\n\n", html)
    C.SITE_FILE.write_text(html, encoding="utf-8")
    return C.SITE_FILE
