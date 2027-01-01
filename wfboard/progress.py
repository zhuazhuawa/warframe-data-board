"""控制台进度显示：单行刷新的文本进度条。

只在交互式终端里原地刷新；输出被重定向到文件时自动退化为按里程碑打印整行，
避免日志被回车符撑成一行。
"""

from __future__ import annotations

import sys
import time
from typing import TextIO

WIDTH = 24


def _ratio(done: int, total: int) -> float:
    if total <= 0:
        return 1.0
    return min(max(done / total, 0.0), 1.0)


def _duration(seconds: float) -> str:
    seconds = max(int(seconds), 0)
    if seconds < 60:
        return f"{seconds} 秒"
    minutes, rest = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes} 分 {rest:02d} 秒"
    hours, minutes = divmod(minutes, 60)
    return f"{hours} 时 {minutes:02d} 分"


def _line(label: str, done: int, total: int, note: str, elapsed: float) -> str:
    frac = _ratio(done, total)
    filled = int(round(frac * WIDTH))
    if done >= total or filled >= WIDTH:
        gauge = "=" * WIDTH
    elif filled <= 0:
        gauge = " " * WIDTH
    else:
        gauge = "=" * (filled - 1) + ">" + " " * (WIDTH - filled)
    parts = [label, f"[{gauge}]", f"{frac * 100:3.0f}%"]
    if total > 0:
        parts.append(f"{done}/{total}")
    if note:
        parts.append(note)
    if done > 0 and 0 < done < total:
        eta = elapsed / done * (total - done)
        parts.append(f"剩余约 {_duration(eta)}")
    return "  ".join(parts)


class Bar:
    """一条进度条：先 update 推进，最后 close 收尾。"""

    def __init__(self, label: str, total: int, stream: TextIO | None = None,
                 indent: str = "   ") -> None:
        self.label = label
        self.total = max(int(total), 0)
        self.stream = stream or sys.stdout
        self.indent = indent
        self.tty = bool(getattr(self.stream, "isatty", lambda: False)())
        self.start = time.monotonic()
        self._last = 0.0
        self._last_pct = -1
        self._done = -1
        self.closed = False

    def _write(self, text: str) -> None:
        try:
            self.stream.write(text)
            self.stream.flush()
        except UnicodeEncodeError:      # 极少数终端编码不吃进度条字符
            self.stream.write(text.encode("ascii", "replace").decode("ascii"))
            self.stream.flush()

    def update(self, done: int, note: str = "") -> None:
        if self.closed or self.total <= 0:      # 总量为 0 表示本轮没有要处理的项目
            return
        done = max(0, int(done))
        self._done = done
        elapsed = time.monotonic() - self.start
        if self.tty:
            if elapsed - self._last < 0.08 and done < self.total:
                return
            self._last = elapsed
            self._write("\r" + self.indent + _line(self.label, done, self.total, note, elapsed))
        else:
            pct = int(_ratio(done, self.total) * 100)
            if pct // 25 > self._last_pct // 25 or done >= self.total:
                self._last_pct = pct
                self._write(self.indent + _line(self.label, done, self.total, note, elapsed) + "\n")

    def close(self, note: str = "") -> None:
        if self.closed:
            return
        if self.total > 0 and self._done < self.total:
            self.update(self.total, note)
        if self.tty and self.total > 0:
            self._write("\n")
        self.closed = True


class Step:
    """把一条进度条包成 with 语句，异常时也能收尾换行。"""

    def __init__(self, label: str, total: int, indent: str = "   ") -> None:
        self.bar = Bar(label, total, indent=indent)

    def __enter__(self) -> Bar:
        self.bar.update(0)
        return self.bar

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.bar.close("中断" if exc_type else "")
        return False
