"""劇透模式（Sherry local patch）。

人設檔裡以「[劇透]」開頭的行只在劇透模式出現，以「[不劇透]」開頭的行只在一般模式出現，
其他行都照常使用。劇透模式可以整個伺服器開，也可以只開某些頻道，預設關閉。
頻道本身、討論串的上層頻道、頻道所在的分類有開，就算劇透模式。

設定方式（.env）：
- SPOILER_REDIS_URL：填了就讀這個 Redis 的 wc:spoiler（開啟劇透模式的伺服器 ID）和
  wc:spoiler-ch（開啟劇透模式的頻道 ID）集合。
  跟魔女機器人共用時填同一個網址（例如 redis://127.0.0.1:6379/2），用典獄長的 /劇透模式 切換。
- SPOILER_GUILDS：沒有 Redis 時用這個。開啟劇透模式的伺服器 ID，用逗號分隔；填 all 就全部開啟。
- SPOILER_CHANNELS：沒有 Redis 時用這個。開啟劇透模式的頻道 ID，用逗號分隔。
"""

import os
import re
import socket
import time
from urllib.parse import unquote, urlparse

SPOILER_KEY = "wc:spoiler"
SPOILER_CHANNEL_KEY = "wc:spoiler-ch"
CACHE_SECONDS = 30
_LINE_RE = re.compile(r"^\[(不?)劇透\]\s?")
_cache: dict[tuple[str, int], tuple[bool, float]] = {}


def _resp(args: list[str]) -> bytes:
    out = [b"*%d\r\n" % len(args)]
    for a in args:
        b = a.encode()
        out.append(b"$%d\r\n%s\r\n" % (len(b), b))
    return b"".join(out)


def _redis_sismember(url: str, key: str, member: str) -> bool:
    """用最簡單的 Redis 協定問 SISMEMBER（不需要額外安裝套件）。"""
    return _redis_sismembers(url, [(key, member)])[0]


def _redis_sismembers(url: str, pairs: list[tuple[str, str]]) -> list[bool]:
    """一次問好幾個 SISMEMBER（同一條連線）。"""
    u = urlparse(url)
    cmds: list[list[str]] = []
    if u.password:
        cmds.append(["AUTH"] + ([unquote(u.username)] if u.username else []) + [unquote(u.password)])
    db = (u.path or "/").lstrip("/")
    if db:
        cmds.append(["SELECT", db])
    head = len(cmds)
    cmds.extend(["SISMEMBER", key, member] for key, member in pairs)
    with socket.create_connection((u.hostname or "127.0.0.1", u.port or 6379), timeout=1.0) as s:
        s.sendall(b"".join(_resp(c) for c in cmds))
        buf = b""
        while buf.count(b"\r\n") < len(cmds):
            chunk = s.recv(1024)
            if not chunk:
                break
            buf += chunk
    replies = buf.split(b"\r\n")[: len(cmds)]
    for r in replies:
        if r.startswith(b"-"):
            raise RuntimeError(r.decode(errors="replace"))
    if len(replies) != len(cmds):
        raise RuntimeError("Redis 回應不完整")
    return [r == b":1" for r in replies[head:]]


def spoiler_channel_ids(bot, channel_id: int | None) -> list[int]:
    """劇透模式要看的頻道：頻道本身、討論串的上層頻道、所在的分類。"""
    if not channel_id:
        return []
    ids = [int(channel_id)]
    ch = bot.get_channel(int(channel_id)) if bot is not None else None
    if ch is not None:
        parent = getattr(ch, "parent", None)
        for x in (getattr(ch, "parent_id", None), getattr(ch, "category_id", None), getattr(parent, "category_id", None)):
            if x and int(x) not in ids:
                ids.append(int(x))
    return ids


def is_spoiler(guild_id: int | None, channel_ids: list[int] | tuple[int, ...] = ()) -> bool:
    """這個伺服器（或這幾個頻道）有沒有開劇透模式（私訊一律當作沒開）。"""
    if not guild_id:
        return False
    url = os.getenv("SPOILER_REDIS_URL", "").strip()
    if not url:
        guilds = [g.strip() for g in os.getenv("SPOILER_GUILDS", "").split(",") if g.strip()]
        channels = {c.strip() for c in os.getenv("SPOILER_CHANNELS", "").split(",") if c.strip()}
        return "all" in guilds or str(guild_id) in guilds or any(str(c) in channels for c in channel_ids)
    now = time.monotonic()
    keys = [(SPOILER_KEY, int(guild_id))] + [(SPOILER_CHANNEL_KEY, int(c)) for c in channel_ids]
    hits = [_cache.get(k) for k in keys]
    if all(h and now - h[1] < CACHE_SECONDS for h in hits):
        return any(h[0] for h in hits)
    try:
        values = _redis_sismembers(url, [(k, str(m)) for k, m in keys])
    except Exception as e:  # 讀不到就沿用上次的結果，沒有就當作沒開
        print(f"⚠️ [spoiler] 讀不到劇透模式設定：{e}")
        values = [h[0] if h else False for h in hits]
    for k, v in zip(keys, values):
        _cache[k] = (v, now)
    return any(values)


def apply_spoiler_mode(prompt: str, guild_id: int | None, channel_ids: list[int] | tuple[int, ...] = ()) -> str:
    """依伺服器（或頻道）的劇透模式，留下或拿掉人設裡標了 [劇透]／[不劇透] 的行。"""
    if "劇透]" not in prompt:
        return prompt
    on = is_spoiler(guild_id, channel_ids)
    lines = []
    for line in prompt.split("\n"):
        m = _LINE_RE.match(line)
        if not m:
            lines.append(line)
        elif (not on) if m.group(1) else on:
            lines.append(line[m.end():])
    return "\n".join(lines)
