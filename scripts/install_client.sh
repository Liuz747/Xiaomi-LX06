#!/bin/bash
# 在笔记本上运行：配置并下载音箱 client
set -e
TOKEN=$(cat ~/open-xiaoai-bridge/CLIENT_TOKEN.txt)
SPEAKER=192.168.1.97
SERVER="ws://192.168.1.203:4399"
SSHOPT="-o HostKeyAlgorithms=+ssh-rsa -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=10"
SSH() { sshpass -p open-xiaoai ssh $SSHOPT root@$SPEAKER "$@"; }

echo "=== [1] 创建目录 + 写 server.txt ==="
SSH "mkdir -p /data/open-xiaoai && echo '$SERVER' > /data/open-xiaoai/server.txt"

echo "=== [2] 写 token.txt (不回显) ==="
printf '%s' "$TOKEN" | SSH "cat > /data/open-xiaoai/token.txt"

echo "=== [3] 确认配置 ==="
SSH "echo -n 'server: '; cat /data/open-xiaoai/server.txt; echo -n 'token字节数: '; wc -c < /data/open-xiaoai/token.txt"

echo "=== [4] 下载 client 二进制 (ARMv7, 从 gitee) ==="
SSH "cd /data/open-xiaoai && if [ ! -f client ]; then curl -L -# -o client.tmp 'https://gitee.com/coderzc/open-xiaoai/releases/download/open-xiaoai-client/client' && chmod +x client.tmp && mv client.tmp client; else echo '已存在 client'; fi; ls -la client; echo -n 'file: '; file client 2>/dev/null || head -c 4 client | xxd 2>/dev/null || true"
echo "=== 完成 ==="
