"""命令行入口：核心命令自实现，其余透传系统 apt。"""

import subprocess
import sys

from aptx import __version__
from aptx.cache import get_stale_days, rebuild
from aptx.core import do_install, do_update, require_root
from aptx.i18n import MSG, detect_lang
from aptx.recommend import prompt_recommendations

REC_INSTALL = 3
REC_REMOVE = 2
TRANSPARENT_BIN = "apt"
# 这些选项表示“不真正改变系统”，安装/卸载后不应触发推荐
_SIMULATE_FLAGS = ("-s", "--simulate", "--dry-run", "--print-uris", "--download-only")


def _transparent(argv: list[str]) -> int:
    """把命令及其选项原样透传给系统 apt，stdout/stderr/退出码透传。"""
    try:
        return subprocess.call([TRANSPARENT_BIN] + argv)
    except FileNotFoundError:
        m = MSG[detect_lang()]
        print(m["transparent_missing"].format(prog=TRANSPARENT_BIN), file=sys.stderr)
        return 127


def _first_package(args: list[str]) -> str | None:
    """取参数里第一个非选项的包名（作为推荐目标）。"""
    for a in args:
        if a.startswith("-"):
            continue
        return a
    return None


def _is_simulate(args: list[str]) -> bool:
    return any(a in _SIMULATE_FLAGS for a in args)


def _os_release() -> tuple[str, str]:
    try:
        with open("/etc/os-release", encoding="utf-8") as f:
            data = {}
            for line in f:
                if "=" not in line:
                    continue
                k, _, v = line.partition("=")
                data[k.strip()] = v.strip().strip('"')
        return data.get("ID", "").lower(), data.get("VERSION_ID", "")
    except OSError:
        return "", ""


def _check_supported(lang: str) -> bool:
    """校验系统是否受支持（Debian >= 12 / Ubuntu LTS >= 22.04）。"""
    sid, ver = _os_release()
    ok = False
    if sid == "debian":
        major = ver.split(".")[0]
        ok = major.isdigit() and int(major) >= 12
    elif sid == "ubuntu":
        parts = ver.split(".")
        ok = (
            len(parts) >= 2
            and parts[1] == "04"
            and parts[0].isdigit()
            and int(parts[0]) >= 22
        )
    if not ok:
        m = MSG[lang]
        print(m["unsupported"].format(distro=f"{sid or 'unknown'} {ver}"), file=sys.stderr)
    return ok


def _install_selected(names: list[str]) -> None:
    do_install(names, detect_lang())


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    lang = detect_lang()
    m = MSG[lang]

    if not argv or argv[0] in ("-h", "--help", "help"):
        print(m["usage"].format(ver=__version__), end="")
        return 0
    if argv[0] in ("-V", "--version", "version"):
        print(f"aptx {__version__}")
        return 0

    cmd = argv[0]

    if cmd == "update":
        require_root(lang)
        if not _check_supported(lang):
            return 1
        cache = do_update()
        count = rebuild(cache)
        print(m["update_ok"])
        print(m["cache_rebuilt"].format(count=count))
        return 0

    if cmd == "install":
        if not argv[1:]:
            print(m["usage"].format(ver=__version__), end="")
            return 2
        require_root(lang)
        if not _check_supported(lang):
            return 1
        if get_stale_days() is None:
            print(m["no_cache"].format(prog="aptx"), file=sys.stderr)
            return 1
        rc = _transparent(["install"] + argv[1:])
        if rc == 0 and not _is_simulate(argv[1:]):
            target = _first_package(argv[1:])
            if target:
                prompt_recommendations(target, REC_INSTALL, lang, _install_selected)
        return rc

    if cmd == "remove":
        if not argv[1:]:
            print(m["usage"].format(ver=__version__), end="")
            return 2
        require_root(lang)
        if not _check_supported(lang):
            return 1
        if get_stale_days() is None:
            print(m["no_cache"].format(prog="aptx"), file=sys.stderr)
            return 1
        rc = _transparent(["remove"] + argv[1:])
        if rc == 0 and not _is_simulate(argv[1:]):
            target = _first_package(argv[1:])
            if target:
                prompt_recommendations(target, REC_REMOVE, lang, _install_selected)
        return rc

    return _transparent(argv)


if __name__ == "__main__":
    sys.exit(main())
