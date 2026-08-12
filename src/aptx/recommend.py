"""推荐算法 + 逐个确认交互。"""

import re
import sys
from typing import Callable, Optional

from aptx.cache import STALE_DAYS, get_package, get_stale_days, keyword_candidates, same_section
from aptx.i18n import MSG

TAGS_FILE = "/var/lib/debtags/pkg-tags"

_PRIO_ORDER = {"required": 0, "important": 1, "standard": 2, "optional": 3, "extra": 4}
_WORD_RE = re.compile(r"[a-z][a-z0-9-]{2,}")


def _prio_key(priority: Optional[str]) -> int:
    return _PRIO_ORDER.get((priority or "").lower(), 99)


def _keywords(summary: Optional[str], max_words: int = 5) -> list[str]:
    """从简介提取关键词（去重、长度 >= 3）。"""
    words: list[str] = []
    for w in _WORD_RE.findall((summary or "").lower()):
        if w not in words:
            words.append(w)
        if len(words) >= max_words:
            break
    return words


def _kw_hit(c: dict, keywords: list[str]) -> bool:
    desc = (c.get("desc_short") or "").lower()
    return any(k in desc for k in keywords)


def _load_tags(path: str = TAGS_FILE) -> dict[str, set[str]]:
    """读取 debtags pkg-tags 文件：name -> set(tags)。失败返回空 dict。"""
    tags: dict[str, set[str]] = {}
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line or "\t" not in line:
                    continue
                name, _, tag_str = line.partition("\t")
                if not name or not tag_str:
                    continue
                tags[name] = {t.strip() for t in tag_str.split(",") if t.strip()}
    except OSError:
        pass
    return tags


def get_recommendations(
    target: str,
    count: int,
    tags_path: str = TAGS_FILE,
    db: Optional[str] = None,
) -> list[dict]:
    """返回最多 count 个推荐候选（dict: name, desc_short, section, priority）。

    排序策略：
      - 有 debtags 数据：按标签重叠度降序；
      - 无 debtags：同 section 内按“简介含关键词”优先，其次 priority；
      - 同 section 候选不足时，用简介关键词在全库补齐。
    """
    info = get_package(target, db=db)
    if not info:
        return []
    section = info.get("section") or ""
    keywords = _keywords(info.get("desc_short"))
    base = same_section(section, [target], limit=max(count * 5, 50), db=db)
    if not base and not keywords:
        return []

    tags = _load_tags(tags_path)
    target_tags = tags.get(target, set()) if tags else set()

    def _key(c: dict):
        if target_tags:
            overlap = len(target_tags & tags.get(c["name"], set()))
        else:
            overlap = 1 if _kw_hit(c, keywords) else 0
        return (-overlap, _prio_key(c.get("priority")), c["name"])

    ranked = sorted(base, key=_key)
    recs = ranked[:count]
    if len(recs) < count and keywords:
        exclude = [target] + [r["name"] for r in recs]
        extra = keyword_candidates(keywords, exclude, count - len(recs), db=db)
        have = {r["name"] for r in recs}
        recs += [c for c in extra if c["name"] not in have]
    return recs[:count]


def prompt_recommendations(
    target: str,
    count: int,
    lang: str,
    install_fn: Callable[[list[str]], None],
    db: Optional[str] = None,
) -> None:
    """逐个展示推荐并询问 y/N，收集后统一安装。非 TTY 时直接跳过。"""
    if not sys.stdin.isatty():
        return
    m = MSG[lang]
    stale = get_stale_days(db=db)
    if stale is None:
        print(m["no_cache"].format(prog="aptx"))
        return
    if stale > STALE_DAYS:
        print(m["cache_stale"].format(days=stale))

    cands = get_recommendations(target, count, db=db)
    if not cands:
        print(m["no_more"])
        return

    to_install: list[str] = []
    for i, c in enumerate(cands, 1):
        print()
        print(m["recommend"].format(i=i, n=len(cands), name=c["name"]))
        print(m["desc"].format(desc=c.get("desc_short") or "(no description)"))
        try:
            answer = input(m["ask"].format(name=c["name"])).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            sys.exit(1)
        if answer in ("y", "yes"):
            to_install.append(c["name"])
            print(m["picked"].format(name=c["name"]))
        else:
            print(m["skipped"].format(name=c["name"]))

    if to_install:
        print(m["installing"])
        install_fn(to_install)
        print(m["done_install"].format(names=", ".join(to_install)))
