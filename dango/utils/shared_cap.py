"""和魔女機器人共用每日聊天上限（Sherry local patch）。

在「共用」的伺服器裡，雪莉每要回一則話，就跟魔女們一起算進 Redis 的
wc:n:<台灣日期>:<伺服器ID>；超過上限就不回，當天第一次超過時說一聲。
上限跟魔女們一樣：wc:caps 裡有這個伺服器就用它，沒有就用 WITCH_CHAT_DAILY_CAP（預設 100）。
沒有設定共用的伺服器照舊，不受限制。

設定方式（.env）：
- SPOILER_REDIS_URL：跟劇透模式共用同一個 Redis（也就是魔女們用的那個）。
  共用上限的伺服器存在 wc:sherry-shared 集合，用典獄長的 /聊天上限 切換。沒填就不會限制。
- WITCH_CHAT_DAILY_CAP：伺服器沒有另外設定時的上限，要跟魔女們的設定一樣，預設 100。
"""

import os
import socket
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote, urlparse

from .spoiler import _resp

SHARED_KEY = "wc:sherry-shared"
CAPS_KEY = "wc:caps"
CACHE_SECONDS = 30
TAIPEI = timezone(timedelta(hours=8))  # 台灣沒有日光節約時間，跟魔女們一樣用台灣日期換日
_shared_cache: dict[int, tuple[bool, float]] = {}


def _read_reply(f):
    line = f.readline()
    if not line:
        raise RuntimeError("Redis 連線中斷")
    kind, rest = line[:1], line[1:-2]
    if kind == b"+":
        return rest.decode()
    if kind == b"-":
        raise RuntimeError(rest.decode(errors="replace"))
    if kind == b":":
        return int(rest)
    if kind == b"$":
        n = int(rest)
        return None if n < 0 else f.read(n + 2)[:-2].decode()
    if kind == b"*":
        n = int(rest)
        return None if n < 0 else [_read_reply(f) for _ in range(n)]
    raise RuntimeError(f"看不懂的 Redis 回應：{line!r}")


def _redis(url: str, *cmds: list[str]) -> list:
    """用最簡單的 Redis 協定送幾個指令，回傳每個指令的結果（不需要額外安裝套件）。"""
    u = urlparse(url)
    pre: list[list[str]] = []
    if u.password:
        pre.append(["AUTH"] + ([unquote(u.username)] if u.username else []) + [unquote(u.password)])
    db = (u.path or "/").lstrip("/")
    if db:
        pre.append(["SELECT", db])
    allc = pre + list(cmds)
    with socket.create_connection((u.hostname or "127.0.0.1", u.port or 6379), timeout=1.0) as s:
        s.sendall(b"".join(_resp(c) for c in allc))
        f = s.makefile("rb")
        replies = [_read_reply(f) for _ in allc]
    return replies[len(pre):]


def _is_shared(url: str, guild_id: int) -> bool:
    now = time.monotonic()
    hit = _shared_cache.get(guild_id)
    if hit and now - hit[1] < CACHE_SECONDS:
        return hit[0]
    try:
        value = _redis(url, ["SISMEMBER", SHARED_KEY, str(guild_id)])[0] == 1
    except Exception as e:  # 讀不到就沿用上次的結果，沒有就當作不共用
        print(f"⚠️ [shared_cap] 讀不到共用上限的設定：{e}")
        value = hit[0] if hit else False
    _shared_cache[guild_id] = (value, now)
    return value


def _default_cap() -> int:
    try:
        return max(1, int(os.getenv("WITCH_CHAT_DAILY_CAP", "100")))
    except ValueError:
        return 100


def check_shared_cap(guild_id: int | None, bot_id: int) -> str:
    """算一次這個伺服器今天的聊天次數。

    回傳 "ok"（照常回覆）、"notify"（超過上限，而且是今天第一次，要說一聲）
    或 "silent"（超過上限，不回）。不是共用的伺服器、私訊、Redis 出錯時一律回 "ok"。
    這個函式會連 Redis（最多等 1 秒），在 async 程式裡請用 asyncio.to_thread 呼叫。
    """
    url = os.getenv("SPOILER_REDIS_URL", "").strip()
    if not guild_id or not url or not _is_shared(url, guild_id):
        return "ok"
    gid = str(guild_id)
    date = datetime.now(TAIPEI).strftime("%Y-%m-%d")
    key = f"wc:n:{date}:{gid}"
    try:
        n, raw_cap = _redis(url, ["INCR", key], ["HGET", CAPS_KEY, gid])
        if n == 1:
            _redis(url, ["EXPIRE", key, str(2 * 24 * 60 * 60)])
        try:
            cap = int(raw_cap) if raw_cap else 0
        except ValueError:
            cap = 0
        if cap <= 0:
            cap = _default_cap()
        if n <= cap:
            return "ok"
        first = _redis(url, ["SET", f"wc:cap:{date}:{gid}:{bot_id}", "1", "NX", "EX", str(24 * 60 * 60)])[0] == "OK"
        return "notify" if first else "silent"
    except Exception as e:  # 計數失敗時不擋雪莉
        print(f"⚠️ [shared_cap] 共用上限計數失敗：{e}")
        return "ok"
