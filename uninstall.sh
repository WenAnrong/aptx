#!/bin/bash
# 卸载 aptx：移除 /usr/bin/aptx 与 /usr/lib/aptx，可选清理推荐缓存
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "需要 root 权限，请用 sudo 运行" >&2
    exit 1
fi

rm -f /usr/bin/aptx
rm -rf /usr/lib/aptx

if [ -d /var/lib/aptx ]; then
    read -rp "是否同时删除推荐缓存 /var/lib/aptx？[y/N] " ans
    case "$ans" in
        [Yy]*)
            rm -rf /var/lib/aptx
            echo "已删除缓存 /var/lib/aptx"
            ;;
        *)
            echo "保留缓存 /var/lib/aptx"
            ;;
    esac
fi

echo "aptx 已卸载"
