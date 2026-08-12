"""系统语言检测与中英文文案。"""

import os

MSG = {
    "zh": {
        "usage": """aptx {ver} — 带软件推荐的 apt 增强封装器

用法:
  sudo aptx update           更新软件源并重建推荐缓存
  sudo aptx install <pkg>    安装软件（成功后推荐 3 款同类）
  sudo aptx remove <pkg>     卸载软件（卸载后推荐 2 款同类）

其余 apt 命令（show/search/list/upgrade/purge/autoremove...）直接透传给系统 apt。
例如: aptx search editor，aptx show vim

用 --version 查看版本。
""",
        "need_root": "需要 root 权限，请用 sudo 运行：sudo {prog} ...",
        "unsupported": "当前系统不受支持（{distro}）。aptx 支持 Debian >= 12 与 Ubuntu >= 22.04 LTS。",
        "no_cache": "尚未执行过 update，请先运行：sudo {prog} update（首次使用必须先更新并重建缓存，之后才能安装/卸载）",
        "cache_stale": "推荐缓存已超过 {days} 天，结果可能过时，建议先运行：sudo {prog} update",
        "recommend": "推荐 {i}/{n}: {name}",
        "desc": "  简介: {desc}",
        "ask": "是否额外安装 {name}? [y/N] ",
        "picked": "已选择安装: {name}",
        "skipped": "跳过: {name}",
        "installing": "正在安装已选择的推荐软件...",
        "done_install": "安装完成: {names}",
        "no_more": "没有更多同类推荐了。",
        "update_ok": "软件源已更新。",
        "cache_rebuilt": "推荐缓存已重建（{count} 个包）。",
        "pkg_not_found": "找不到软件包: {name}",
        "commit_failed": "apt 操作失败: {err}",
        "transparent_missing": "找不到系统命令 {prog}，请确认已安装 apt。",
    },
    "en": {
        "usage": """aptx {ver} — an apt wrapper with software recommendations

Usage:
  sudo aptx update           Update package lists and rebuild recommendation cache
  sudo aptx install <pkg>    Install a package (recommends 3 similar packages)
  sudo aptx remove <pkg>     Remove a package (recommends 2 similar packages)

Other apt commands (show/search/list/upgrade/purge/autoremove...) are passed
through to the system apt. E.g. aptx search editor, aptx show vim

Use --version to show the version.
""",
        "need_root": "Root privileges required. Run with sudo: sudo {prog} ...",
        "unsupported": "Unsupported system ({distro}). aptx supports Debian >= 12 and Ubuntu >= 22.04 LTS.",
        "no_cache": "No update has been run yet. Run: sudo {prog} update (an initial update is required before installing/removing)",
        "cache_stale": "Recommendation cache is {days} days old; results may be stale. Run: sudo {prog} update",
        "recommend": "Recommendation {i}/{n}: {name}",
        "desc": "  Description: {desc}",
        "ask": "Install {name} as well? [y/N] ",
        "picked": "Will install: {name}",
        "skipped": "Skipped: {name}",
        "installing": "Installing selected recommendations...",
        "done_install": "Installed: {names}",
        "no_more": "No more recommendations.",
        "update_ok": "Package lists updated.",
        "cache_rebuilt": "Recommendation cache rebuilt ({count} packages).",
        "pkg_not_found": "Package not found: {name}",
        "commit_failed": "apt operation failed: {err}",
        "transparent_missing": "System command {prog} not found. Make sure apt is installed.",
    },
}


def detect_lang() -> str:
    """按系统语言返回 'zh' 或 'en'。LANG 以 zh 开头视为中文。"""
    lang = os.environ.get("LC_ALL") or os.environ.get("LANG") or "en_US.UTF-8"
    return "zh" if str(lang).lower().startswith("zh") else "en"
