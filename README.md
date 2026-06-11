# 小爱音箱 Pro LX06 接入 AI 全记录

> 把一台小爱音箱 Pro（LX06）刷机改造，接入 [open-xiaoai-bridge](https://github.com/coderzc/open-xiaoai-bridge) + OpenClaw，
> 实现自定义唤醒词「小六」、AI 连续对话、对话打断、远程播报。本仓库是这次改造的**完整实战记录**——
> 包含每一步操作、所有踩过的坑、翻过的错误、配置与代码改动，供复现与排错参考。
>
> 记录日期：2026-06-11

---

## 0. 目标

让小爱音箱 LX06 能够：

- ✅ 用自定义唤醒词（最终定为「**小六**」）唤醒，跟 AI 连续对话
- ✅ 对话随时打断（喊"小爱同学"）
- ✅ 远程通过 HTTP API 让音箱播报文字 / 音频
- ⚠️ 操控电脑、服务器（接 OpenClaw agent 执行命令）—— **链路已搭好，exec 实际执行待后续调试**
- ⏳ 修改音色（豆包 TTS 克隆音色）—— 待配火山引擎密钥
- ⏳ 接入更多 AI 工具 —— 通过 OpenClaw skills 扩展

## 1. 拓扑与环境

```
┌─────────────────┐   WebSocket :4399    ┌──────────────────────────┐
│  小爱音箱 LX06    │ ───(麦克风音频流)──▶ │  笔记本 liuz747-T480s      │
│  192.168.1.97    │ ◀──(播放/控制指令)── │  192.168.1.203 (Ubuntu)   │
│  刷补丁固件        │                      │                          │
│  /data/open-     │                      │  ┌────────────────────┐  │
│   xiaoai/client  │                      │  │ open-xiaoai-bridge │  │
└─────────────────┘                      │  │ (Docker, host 网络) │  │
                                          │  │  4399 / 9092       │  │
                                          │  └─────────┬──────────┘  │
                                          │            │ ws:18789    │
                                          │  ┌─────────▼──────────┐  │
                                          │  │ OpenClaw Gateway   │  │
                                          │  │ (systemd, agent    │  │
                                          │  │  main = kimi-k2.6) │  │
                                          │  └────────────────────┘  │
                                          └──────────────────────────┘
```

| 角色 | 主机 | 关键信息 |
|------|------|----------|
| 小爱音箱 LX06 | `192.168.1.97` | 固件 1.94.13，补丁固件，SSH root（dropbear，默认密码 `open-xiaoai`） |
| 笔记本 | `192.168.1.203` (`liuz747-T480s`, Ubuntu 6.17 内核) | 跑 bridge + OpenClaw，有 clash 代理 `127.0.0.1:7897` |
| Claude 操作入口 | 反向隧道 | `ssh -p 2222 liuz747@localhost` 连回笔记本，再跳音箱 |

设备发现：音箱在局域网 mDNS 广播 `_mi-connect`，miio 协议（UDP 54321）有响应，实例名含 `LX06`，据此定位 IP `192.168.1.97`。

## 2. 文档索引

| 文档 | 内容 |
|------|------|
| [docs/01-刷机.md](docs/01-刷机.md) | Linux 下给 LX06 刷补丁固件（官方只有 Win/macOS 工具，自建 Linux 方案） |
| [docs/02-client与bridge部署.md](docs/02-client与bridge部署.md) | 音箱 client 安装 + 开机自启；笔记本 Docker 部署 bridge + 接 OpenClaw |
| [docs/03-唤醒词与小六.md](docs/03-唤醒词与小六.md) | KWS 唤醒词真实机制、把"龙虾"改名"小六"、两字短词加 boost |
| [docs/04-踩坑记录.md](docs/04-踩坑记录.md) | **重点**：15 个踩过的坑与解决方法 |
| [docs/05-运维手册.md](docs/05-运维手册.md) | 日常操作：重启、改配置、回退、排错速查 |
| [scripts/](scripts/) | 实际用到的脚本（刷机、启动、配置注入） |

## 3. 当前状态总览

| 能力 | 状态 | 说明 |
|------|------|------|
| 刷机（LX06 → 补丁固件 1.94.13） | ✅ | system0/boot0，原系统留 system1 可回退 |
| client 安装 + 开机自启 | ✅ | `/data/init.sh`，断电重启自动恢复 |
| bridge 部署 + 接 OpenClaw | ✅ | Docker host 网络，token 鉴权 |
| 远程播报（HTTP API） | ✅ | `POST :9092/api/play/text` |
| 语音对话（唤醒→识别→AI→播放） | ✅ | 已切 `xiaoai_asr`，识别精度高 |
| 自定义唤醒词「小六」 | ✅ | boost 2.5 + 阈值 0.12，两字短词可靠触发 |
| 对话打断 | ✅ | 内置，喊"小爱同学"打断 |
| 操控电脑 / 服务器（exec） | ⚠️ | exec-approvals 已设 full，但 agent 实际执行命令未跑通，待调试 |
| 修改音色（豆包 TTS） | ⏳ | 需配火山引擎 `app_id`/`access_key` |

## 4. 一句话复盘

物理刷机是唯一卡点（需拆机接 Micro USB，且官方无 Linux 刷机工具——自己用 khadas aml `update` + 手搓 libusb-0.1 依赖解决）；
软件侧最磨人的是几个"看起来通了其实没通"的坑：bridge 重启后音频流不恢复、TCP 半开连接卡死单连接服务、KWS 唤醒词是汉字编码被终端乱码误导、给 OpenClaw 加 `tools.exec.mode` 直接让 gateway 崩溃循环。详见 [踩坑记录](docs/04-踩坑记录.md)。
