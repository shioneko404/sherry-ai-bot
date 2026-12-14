"""雪莉自己的每日聊天上限（Sherry local patch）。

有設定上限的伺服器，雪莉每要回一則話就算一次（Redis 的 wc:sn:<時段>:<伺服器ID>），
超過上限就不回，這個時段第一次超過時說一聲。上限存在 Redis 的 wc:sherry-caps（伺服器 ID → 每天幾句），
用典獄長的 /聊天上限「雪莉上限」設定。這個計數跟魔女們的分開，不會吃掉魔女的句數。
沒有設定上限的伺服器照舊，不受限制。

重置間隔跟魔女們共用（Redis 的 wc:periods，伺服器 ID → 小時，典獄長的 /聊天上限「重置間隔」）：
沒設定就是每天台灣時間 0 點重置；設成 1、2、3、4、6、8、12 小時的話，每天的句數平均分到每一段
（四捨五入、至少 1 句），時段從台灣時間 0 點開始切，時段的寫法是 2026-12-15T06。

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
PERIODS_KEY = "wc:periods"
PERIOD_HOURS = (1, 2, 3, 4, 6, 8, 12, 24)
CACHE_SECONDS = 30
TAIPEI = timezone(timedelta(hours=8))  # 台灣沒有日光節約時間，跟魔女們一樣用台灣日期換日
_cap_cache: dict[int, tuple[int, int, float]] = {}  # 伺服器 → (每天幾句, 幾小時重置, 讀取時間)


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


def _cap_of(url: str, guild_id: int) -> tuple[int, int]:
    """這個伺服器的雪莉每日上限（0 表示沒有設定＝不限制）和幾小時重置一次。結果快取 30 秒。"""
    now = time.monotonic()
    hit = _cap_cache.get(guild_id)
    if hit and now - hit[2] < CACHE_SECONDS:
        return hit[0], hit[1]
    try:
        raw_cap, raw_hours = _redis(url, ["HGET", CAPS_KEY, str(guild_id)], ["HGET", PERIODS_KEY, str(guild_id)])
        cap = int(raw_cap) if raw_cap else 0
        hours = int(raw_hours) if raw_hours and int(raw_hours) in PERIOD_HOURS else 24
    except Exception as e:  # 讀不到就沿用上次的結果，沒有就當作不限制
        print(f"⚠️ [daily_cap] 讀不到雪莉的聊天上限：{e}")
        cap, hours = (hit[0], hit[1]) if hit else (0, 24)
    _cap_cache[guild_id] = (cap, hours, now)
    return cap, hours


def _period(hours: int) -> tuple[str, str | None, int]:
    """現在的時段：(計數用的 key 片段, 下次重置的時間「15:00」或 None＝每天一次, 時段長度秒數)。"""
    now = datetime.now(TAIPEI)
    date = now.strftime("%Y-%m-%d")
    if hours >= 24:
        return date, None, 24 * 60 * 60
    start = now.hour // hours * hours
    return f"{date}T{start:02d}", f"{(start + hours) % 24:02d}:00", hours * 60 * 60


def _period_cap(cap: int, hours: int) -> int:
    """每天的句數平均分到每一段（四捨五入、至少 1 句；跟魔女們的算法一樣）。"""
    return cap if hours >= 24 else max(1, int(cap * hours / 24 + 0.5))


def next_reset(guild_id: int | None) -> str | None:
    """這個伺服器下次重置的時間（「15:00」）；每天重置一次或沒設定時回 None。只讀快取，不連 Redis。"""
    hit = _cap_cache.get(guild_id) if guild_id else None
    return _period(hit[1])[1] if hit else None


def check_daily_cap(guild_id: int | None, bot_id: int) -> str:
    """算一次雪莉在這個伺服器這個時段的回話次數。

    回傳 "ok"（照常回覆）、"notify"（超過上限，而且是這個時段第一次，要說一聲）
    或 "silent"（超過上限，不回）。沒設定上限的伺服器、私訊、Redis 出錯時一律回 "ok"。
    這個函式會連 Redis（最多等 1 秒），在 async 程式裡請用 asyncio.to_thread 呼叫。
    """
    url = os.getenv("SPOILER_REDIS_URL", "").strip()
    if not guild_id or not url:
        return "ok"
    cap, hours = _cap_of(url, guild_id)
    if cap <= 0:
        return "ok"
    gid = str(guild_id)
    span, _, ttl = _period(hours)
    key = f"wc:sn:{span}:{gid}"
    try:
        n = _redis(url, ["INCR", key])[0]
        if n == 1:
            _redis(url, ["EXPIRE", key, str(2 * 24 * 60 * 60)])
        if n <= _period_cap(cap, hours):
            return "ok"
        first = _redis(url, ["SET", f"wc:scap:{span}:{gid}:{bot_id}", "1", "NX", "EX", str(ttl)])[0] == "OK"
        return "notify" if first else "silent"
    except Exception as e:  # 計數失敗時不擋雪莉
        print(f"⚠️ [daily_cap] 雪莉的聊天上限計數失敗：{e}")
        return "ok"
