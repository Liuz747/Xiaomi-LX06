#!/bin/bash
# LX06 小爱音箱 Pro 刷机脚本（基于 khadas aml-flash-tool 的 Linux update 工具）
# 用法: sudo ./flash-lx06.sh
set -u

DIR="$(cd "$(dirname "$0")" && pwd)"
UPDATE="$DIR/update"
export LD_LIBRARY_PATH="$DIR/lib"
FIRMWARE="$DIR/LX06_1.94.13_patched.squashfs"
EXPECTED_SIZE=38453248

red()   { printf '\033[31m%s\033[0m\n' "$*"; }
green() { printf '\033[32m%s\033[0m\n' "$*"; }
yellow(){ printf '\033[33m%s\033[0m\n' "$*"; }

[ "$(id -u)" = 0 ] || { red "请用 sudo 运行此脚本"; exit 1; }
[ -x "$UPDATE" ] || { red "找不到 update 工具: $UPDATE"; exit 1; }
[ -f "$FIRMWARE" ] || { red "找不到固件: $FIRMWARE"; exit 1; }

actual_size=$(stat -c %s "$FIRMWARE")
if [ "$actual_size" != "$EXPECTED_SIZE" ]; then
    red "固件大小不匹配! 期望 $EXPECTED_SIZE 实际 $actual_size，禁止刷写"
    exit 1
fi
green "✓ 固件校验通过: $FIRMWARE ($actual_size 字节)"

yellow ""
yellow "============================================================"
yellow " 请现在【拔掉音箱电源，再重新插上】"
yellow " 脚本会自动尝试捕获 USB 烧录窗口（最多等 120 秒）..."
yellow "============================================================"
yellow ""

found=0
deadline=$((SECONDS + 120))
while [ $SECONDS -lt $deadline ]; do
    out=$("$UPDATE" identify 2>&1)
    if echo "$out" | grep -qi "firmware version"; then
        green "✓ 已连接到设备: $(echo "$out" | grep -i 'firmware version')"
        found=1
        break
    fi
    sleep 0.2
done

if [ $found != 1 ]; then
    red "未检测到设备。请检查："
    red "  1. 数据线插在主板 Micro USB 调试口且支持数据传输"
    red "  2. 重新拔插电源后立刻观察"
    red "  3. dmesg | tail 查看是否有 USB 设备插入记录"
    exit 1
fi

echo ""
yellow "[2/4] 设置 uboot 启动延时 15s（给以后的刷机留窗口）..."
"$UPDATE" bulkcmd "setenv bootdelay 15" || { red "setenv bootdelay 失败"; exit 1; }

yellow "[3/4] 设置 boot0 为启动分区..."
"$UPDATE" bulkcmd "setenv boot_part boot0" || { red "setenv boot_part 失败"; exit 1; }
"$UPDATE" bulkcmd "saveenv" || { red "saveenv 失败"; exit 1; }
green "✓ 环境变量已保存 (boot_part=boot0, bootdelay=15)"

echo ""
yellow "[4/4] 刷写补丁固件到 system0 分区（约 38MB，请耐心等待，不要断电！）..."
if "$UPDATE" partition system0 "$FIRMWARE"; then
    echo ""
    green "============================================================"
    green " ✅ 刷机成功！"
    green " 请拔掉数据线和电源，重新插电重启音箱。"
    green " 开机后约 1-2 分钟，音箱会正常联网。"
    green " 然后可以 SSH 登录: ssh -o HostKeyAlgorithms=+ssh-rsa root@192.168.1.97"
    green " 默认密码: open-xiaoai"
    green "============================================================"
else
    red "刷写失败。教程提示：可以多试几次，不一定是真的无法刷机。"
    red "直接重新运行本脚本重试即可（无需重新拔插电源，窗口还在）。"
    red "如果反复失败想恢复原系统：sudo $UPDATE bulkcmd \"setenv boot_part boot1\" && sudo $UPDATE bulkcmd saveenv"
    exit 1
fi
