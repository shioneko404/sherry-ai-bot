"""雪莉自己的每日聊天上限（Sherry local patch）。

有設定上限的伺服器，雪莉每要回一則話就算一次（Redis 的 wc:sn:<台灣日期>:<伺服器ID>），
超過上限就不回；超過之後，每個人當天第一次找她時會說一聲（同一個人之後就不再回）。上限存在 Redis 的 wc:sherry-caps（伺服器 ID → 句數），
用典獄長的 /聊天上限「雪莉上限」設定。這個計數跟魔女們的分開，不會吃掉魔女的句數。
沒有設定上限的伺服器照舊，不受限制。

設定方式（.env）：
- SPOILER_REDIS_URL：跟劇透模式共用同一個 Redis（也就是魔女們用的那個）。沒填就不會限制。
"""

import os
import socket
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote, urlparse

from .spoiler import _resp

CAPS_KEY = "wc:sherry-caps"
CACHE_SECONDS = 30
TAIPEI = timezone(timedelta(hours=8))  # 台灣沒有日光節約時間，跟魔女們一樣用台灣日期換日
_cap_cache: dict[int, tuple[int, float]] = {}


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


def _cap_of(url: str, guild_id: int) -> int:
    """這個伺服器的雪莉上限；0 表示沒有設定（不限制）。結果快取 30 秒。"""
    now = time.monotonic()
    hit = _cap_cache.get(guild_id)
    if hit and now - hit[1] < CACHE_SECONDS:
        return hit[0]
    try:
        raw = _redis(url, ["HGET", CAPS_KEY, str(guild_id)])[0]
        value = int(raw) if raw else 0
    except Exception as e:  # 讀不到就沿用上次的結果，沒有就當作不限制
        print(f"⚠️ [daily_cap] 讀不到雪莉的聊天上限：{e}")
        value = hit[0] if hit else 0
    _cap_cache[guild_id] = (value, now)
    return value


def check_daily_cap(guild_id: int | None, bot_id: int, user_id: int | None = None) -> str:
    """算一次雪莉在這個伺服器今天的回話次數。

    回傳 "ok"（照常回覆）、"notify"（超過上限，而且是這個人今天第一次碰到，要說一聲；沒給 user_id 就是整個伺服器第一次）
    或 "silent"（超過上限，不回）。沒設定上限的伺服器、私訊、Redis 出錯時一律回 "ok"。
    這個函式會連 Redis（最多等 1 秒），在 async 程式裡請用 asyncio.to_thread 呼叫。
    """
    url = os.getenv("SPOILER_REDIS_URL", "").strip()
    if not guild_id or not url:
        return "ok"
    cap = _cap_of(url, guild_id)
    if cap <= 0:
        return "ok"
    gid = str(guild_id)
    date = datetime.now(TAIPEI).strftime("%Y-%m-%d")
    key = f"wc:sn:{date}:{gid}"
    try:
        n = _redis(url, ["INCR", key])[0]
        if n == 1:
            _redis(url, ["EXPIRE", key, str(2 * 24 * 60 * 60)])
        if n <= cap:
            return "ok"
        who = f":{user_id}" if user_id else ""
        first = _redis(url, ["SET", f"wc:scap:{date}:{gid}:{bot_id}{who}", "1", "NX", "EX", str(24 * 60 * 60)])[0] == "OK"
        return "notify" if first else "silent"
    except Exception as e:  # 計數失敗時不擋雪莉
        print(f"⚠️ [daily_cap] 雪莉的聊天上限計數失敗：{e}")
        return "ok"
