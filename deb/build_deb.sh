#!/bin/bash
# 构建 aptx 的 .deb 安装包：aptx_<VERSION>_all.deb
# 用法: ./deb/build_deb.sh [VERSION]
set -euo pipefail

VERSION="${1:-0.1.0}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PKG="aptx_${VERSION}_all"
BUILD="$(mktemp -d)"
OUT="$ROOT/${PKG}.deb"

trap 'rm -rf "$BUILD"' EXIT

if [ ! -d "$ROOT/src/aptx" ]; then
    echo "错误: 找不到 $ROOT/src/aptx，请在项目根目录构建" >&2
    exit 1
fi

mkdir -p "$BUILD/$PKG/DEBIAN"
mkdir -p "$BUILD/$PKG/usr/bin"
mkdir -p "$BUILD/$PKG/usr/lib/aptx"
mkdir -p "$BUILD/$PKG/usr/share/doc/aptx"

# control 文件（注入版本号，并自愈 Description 续行缩进，防止格式化工具破坏）
sed "s/^Version: .*/Version: $VERSION/" "$ROOT/deb/control" \
  | awk '/^Description:/{c=1; print; next} c && NF && $0 !~ /^[[:space:]]/{print " " $0; next} {print}' \
  > "$BUILD/$PKG/DEBIAN/control"

# 安装版入口脚本
cat > "$BUILD/$PKG/usr/bin/aptx" <<'EOF'
#!/usr/bin/env python3
import os
import sys

sys.path.insert(0, "/usr/lib/aptx")
from aptx.cli import main

if __name__ == "__main__":
    sys.exit(main())
EOF
chmod 755 "$BUILD/$PKG/usr/bin/aptx"

# 包代码（排除 __pycache__）
cp -r "$ROOT/src/aptx" "$BUILD/$PKG/usr/lib/aptx/"
find "$BUILD/$PKG/usr/lib/aptx" -type d -name __pycache__ -exec rm -rf {} +

# 文档
cp "$ROOT/README.md" "$BUILD/$PKG/usr/share/doc/aptx/README.md" 2>/dev/null || true
cat > "$BUILD/$PKG/usr/share/doc/aptx/copyright" <<'EOF'
Copyright: 2026 aptx developers
License: MIT
EOF
cat > "$BUILD/$PKG/usr/share/doc/aptx/changelog" <<EOF
aptx ($VERSION) stable; urgency=medium

  * Initial release.

 -- aptx developers <aptx@example.com>  $(date -R)
EOF

# 打包（属主固定为 root）
dpkg-deb --build --root-owner-group "$BUILD/$PKG" "$OUT" >/dev/null

echo "已生成: $OUT"
