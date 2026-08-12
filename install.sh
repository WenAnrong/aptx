#!/bin/bash
# 安装 aptx：/usr/bin/aptx + /usr/lib/aptx（卸载用 uninstall.sh）
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"

if [ "$(id -u)" -ne 0 ]; then
    echo "需要 root 权限，请用 sudo 运行" >&2
    exit 1
fi

echo "安装依赖: python3 python3-apt python3-distro"
apt-get update -qq
apt-get install -y --no-install-recommends python3 python3-apt python3-distro

echo "复制代码到 /usr/lib/aptx"
install -d /usr/lib/aptx
cp -r "$ROOT/src/aptx" /usr/lib/aptx/
find /usr/lib/aptx -type d -name __pycache__ -exec rm -rf {} +

echo "安装命令到 /usr/bin/aptx"
cat > /usr/bin/aptx <<'EOF'
#!/usr/bin/env python3
import os
import sys

sys.path.insert(0, "/usr/lib/aptx")
from aptx.cli import main

if __name__ == "__main__":
    sys.exit(main())
EOF
chmod 755 /usr/bin/aptx

echo "完成！运行: sudo aptx update"
