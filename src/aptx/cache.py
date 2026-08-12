"""SQLite 推荐缓存：aptx update 时重建，推荐时查询。"""

import os
import sqlite3
import time
from typing import Any, Optional

CACHE_DIR = "/var/lib/aptx"
CACHE_DB = os.path.join(CACHE_DIR, "cache.db")
STALE_DAYS = 7

_SCHEMA = """CREATE TABLE IF NOT EXISTS packages (
    name TEXT PRIMARY KEY,
    desc_short TEXT,
    desc_long TEXT,
    section TEXT,
    installed INTEGER DEFAULT 0,
    priority TEXT,
    essential INTEGER DEFAULT 0
)"""


def _connect(db: str = CACHE_DB) -> sqlite3.Connection:
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db: str = CACHE_DB) -> None:
    conn = _connect(db)
    try:
        conn.execute(_SCHEMA)
        conn.execute(
            "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)"
        )
        conn.commit()
    finally:
        conn.close()


def rebuild(cache: Any, db: str = CACHE_DB) -> int:
    """用 apt.Cache() 重建推荐缓存，返回写入的包数量。"""
    os.makedirs(os.path.dirname(db), exist_ok=True)
    init_db(db)
    conn = _connect(db)
    count = 0
    try:
        conn.execute("DELETE FROM packages")
        for pkg in cache:
            ver = pkg.candidate
            if ver is None:
                continue
            conn.execute(
                "INSERT OR REPLACE INTO packages"
                "(name, desc_short, desc_long, section, installed, priority, essential) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    pkg.name,
                    (ver.summary or "")[:200],
                    (ver.description or ver.raw_description or "")[:2000],
                    (ver.section or "").rsplit("/", 1)[-1],
                    int(bool(pkg.is_installed)),
                    ver.priority or "",
                    int(bool(getattr(pkg, "essential", False))),
                ),
            )
            count += 1
        conn.execute(
            "INSERT OR REPLACE INTO meta(key, value) VALUES ('build_time', ?)",
            (str(int(time.time())),),
        )
        conn.commit()
    finally:
        conn.close()
    return count


def get_stale_days(db: str = CACHE_DB) -> Optional[int]:
    """缓存年龄（天）。无缓存/无时间戳返回 None。"""
    db = db or CACHE_DB
    if not os.path.exists(db):
        return None
    conn = _connect(db)
    try:
        row = conn.execute("SELECT value FROM meta WHERE key='build_time'").fetchone()
    finally:
        conn.close()
    if row is None:
        return None
    try:
        build = int(row["value"])
    except (TypeError, ValueError):
        return None
    return max(0, int((time.time() - build) // 86400))


def get_package(name: str, db: str = CACHE_DB) -> Optional[dict]:
    db = db or CACHE_DB
    conn = _connect(db)
    try:
        row = conn.execute(
            "SELECT name, desc_short, section, installed, priority, essential "
            "FROM packages WHERE name = ?",
            (name,),
        ).fetchone()
    finally:
        conn.close()
    return dict(row) if row else None


def same_section(
    section: str,
    exclude: list[str],
    limit: int,
    db: str = CACHE_DB,
) -> list[dict]:
    """返回同 section、未安装、非 essential 的候选（按 priority 与名称排序）。"""
    db = db or CACHE_DB
    order = (
        "ORDER BY CASE priority WHEN 'required' THEN 0 WHEN 'important' THEN 1 "
        "WHEN 'standard' THEN 2 ELSE 3 END, name LIMIT ?"
    )
    conn = _connect(db)
    try:
        if exclude:
            placeholders = ",".join("?" * len(exclude))
            sql = (
                "SELECT name, desc_short, section, priority FROM packages "
                "WHERE section = ? AND installed = 0 AND essential = 0 "
                f"AND name NOT IN ({placeholders}) {order}"
            )
            rows = conn.execute(sql, [section, *exclude, limit]).fetchall()
        else:
            sql = (
                "SELECT name, desc_short, section, priority FROM packages "
                "WHERE section = ? AND installed = 0 AND essential = 0 " + order
            )
            rows = conn.execute(sql, [section, limit]).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


def keyword_candidates(
    keywords: list[str],
    exclude: list[str],
    limit: int,
    db: str = CACHE_DB,
) -> list[dict]:
    """全库按简介关键词匹配的候选（未安装、非 essential）。"""
    db = db or CACHE_DB
    if not keywords:
        return []
    conn = _connect(db)
    try:
        conds = " OR ".join(["desc_short LIKE ?"] * len(keywords))
        params = [f"%{k}%" for k in keywords]
        order = (
            "ORDER BY CASE priority WHEN 'required' THEN 0 WHEN 'important' THEN 1 "
            "WHEN 'standard' THEN 2 ELSE 3 END, name LIMIT ?"
        )
        if exclude:
            ph = ",".join("?" * len(exclude))
            sql = (
                "SELECT name, desc_short, section, priority FROM packages "
                f"WHERE installed = 0 AND essential = 0 AND ({conds}) "
                f"AND name NOT IN ({ph}) {order}"
            )
            rows = conn.execute(sql, params + exclude + [limit]).fetchall()
        else:
            sql = (
                "SELECT name, desc_short, section, priority FROM packages "
                f"WHERE installed = 0 AND essential = 0 AND ({conds}) {order}"
            )
            rows = conn.execute(sql, params + [limit]).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]
