"""安装/卸载/更新：封装 python-apt。"""

import os
import sys

import apt
from apt.progress import base as apt_progress_base
from apt.progress import text as apt_progress_text

from aptx.i18n import MSG, detect_lang


def require_root(lang: str | None = None) -> None:
    """非 root 时提示并退出。"""
    if os.geteuid() != 0:
        m = MSG[lang or detect_lang()]
        print(m["need_root"].format(prog="aptx"), file=sys.stderr)
        sys.exit(1)


def do_update() -> apt.Cache:
    """执行 apt update，返回刷新后的 Cache。"""
    cache = apt.Cache()
    cache.update(apt_progress_text.AcquireProgress())
    cache.open(None)
    return cache


def _commit(cache: apt.Cache) -> None:
    cache.commit(
        apt_progress_text.AcquireProgress(),
        apt_progress_base.InstallProgress(),
    )


def do_install(names: list[str], lang: str) -> None:
    m = MSG[lang]
    cache = apt.Cache()
    for name in names:
        if name not in cache:
            print(m["pkg_not_found"].format(name=name), file=sys.stderr)
            sys.exit(1)
        pkg = cache[name]
        if pkg.is_installed:
            continue
        pkg.mark_install()
    try:
        _commit(cache)
    except Exception as e:  # noqa: BLE001
        print(m["commit_failed"].format(err=e), file=sys.stderr)
        sys.exit(1)


def do_remove(names: list[str], lang: str) -> None:
    m = MSG[lang]
    cache = apt.Cache()
    for name in names:
        if name not in cache:
            print(m["pkg_not_found"].format(name=name), file=sys.stderr)
            sys.exit(1)
        cache[name].mark_delete(purge=False)
    try:
        _commit(cache)
    except Exception as e:  # noqa: BLE001
        print(m["commit_failed"].format(err=e), file=sys.stderr)
        sys.exit(1)
