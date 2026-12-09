"""劇透模式（Sherry local patch）。

人設檔裡以「[劇透]」開頭的行只在劇透模式出現，以「[不劇透]」開頭的行只在一般模式出現，
其他行都照常使用。劇透模式每個伺服器分開設定，預設關閉。

設定方式（.env）：
- SPOILER_REDIS_URL：填了就讀這個 Redis 的 wc:spoiler 集合（裡面是開啟劇透模式的伺服器 ID）。
  跟魔女機器人共用時填同一個網址（例如 redis://127.0.0.1:6379/2），用典獄長的 /劇透模式 切換。
- SPOILER_GUILDS：沒有 Redis 時用這個。開啟劇透模式的伺服器 ID，用逗號分隔；填 all 就全部開啟。
"""

import os
import re
import socket
import time
from urllib.parse import unquote, urlparse

SPOILER_KEY = "wc:spoiler"
CACHE_SECONDS = 30
_LINE_RE = re.compile(r"^\[(不?)劇透\]\s?")
_cache: dict[int, tuple[bool, float]] = {}


def _resp(args: list[str]) -> bytes:
    out = [b"*%d\r\n" % len(args)]
    for a in args:
        b = a.encode()
        out.append(b"$%d\r\n%s\r\n" % (len(b), b))
    return b"".join(out)


def _redis_sismember(url: str, key: str, member: str) -> bool:
    """用最簡單的 Redis 協定問 SISMEMBER（不需要額外安裝套件）。"""
    u = urlparse(url)
    cmds: list[list[str]] = []
    if u.password:
        cmds.append(["AUTH"] + ([unquote(u.username)] if u.username else []) + [unquote(u.password)])
    db = (u.path or "/").lstrip("/")
    if db:
        cmds.append(["SELECT", db])
    cmds.append(["SISMEMBER", key, member])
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
    return len(replies) == len(cmds) and replies[-1] == b":1"


def is_spoiler(guild_id: int | None) -> bool:
    """這個伺服器有沒有開劇透模式（私訊一律當作沒開）。"""
    if not guild_id:
        return False
    url = os.getenv("SPOILER_REDIS_URL", "").strip()
    if not url:
        guilds = [g.strip() for g in os.getenv("SPOILER_GUILDS", "").split(",") if g.strip()]
        return "all" in guilds or str(guild_id) in guilds
    now = time.monotonic()
    hit = _cache.get(guild_id)
    if hit and now - hit[1] < CACHE_SECONDS:
        return hit[0]
    try:
        value = _redis_sismember(url, SPOILER_KEY, str(guild_id))
    except Exception as e:  # 讀不到就沿用上次的結果，沒有就當作沒開
        print(f"⚠️ [spoiler] 讀不到劇透模式設定：{e}")
        value = hit[0] if hit else False
    _cache[guild_id] = (value, now)
    return value


def apply_spoiler_mode(prompt: str, guild_id: int | None) -> str:
    """依伺服器的劇透模式，留下或拿掉人設裡標了 [劇透]／[不劇透] 的行。"""
    if "劇透]" not in prompt:
        return prompt
    on = is_spoiler(guild_id)
    lines = []
    for line in prompt.split("\n"):
        m = _LINE_RE.match(line)
        if not m:
            lines.append(line)
        elif (not on) if m.group(1) else on:
            lines.append(line[m.end():])
    return "\n".join(lines)
