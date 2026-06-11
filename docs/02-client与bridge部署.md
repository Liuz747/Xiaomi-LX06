# 02 · Client 安装与 Bridge 部署

## 一、音箱端：安装 client + 开机自启

client 是音箱上的 Rust 补丁程序，负责把麦克风音频流转发给 bridge、执行 bridge 下发的指令（播放/录音/shell）。

### 配置与下载

```bash
# 在音箱上（ssh root@192.168.1.97）
mkdir -p /data/open-xiaoai
echo 'ws://192.168.1.203:4399' > /data/open-xiaoai/server.txt   # bridge 地址
echo '<OPEN_XIAOAI_TOKEN>'     > /data/open-xiaoai/token.txt     # 鉴权 token（与 bridge 一致）

# 下载 ARMv7 client 二进制（gitee）
cd /data/open-xiaoai
curl -L -o client \
  https://gitee.com/coderzc/open-xiaoai/releases/download/open-xiaoai-client/client
chmod +x client
```

### 开机自启

补丁固件支持开机执行 `/data/init.sh`。直接用官方 `boot.sh`：

```bash
curl -sL -o /data/init.sh \
  https://gitee.com/coderzc/open-xiaoai/raw/main/packages/client-rust/boot.sh
chmod +x /data/init.sh
sync && reboot
```

`boot.sh` 开机时：等网络 → （client 已存在则跳过下载）→ 读 server.txt/token.txt → 前台运行 client。
重启后约 30 秒 client 自动连上 bridge。**断电重启也会自动恢复。**

> ⚠️ 音箱是 BusyBox，**没有 `setsid`/`nohup`**。手动后台跑 client（ssh 一断就被杀）很麻烦，
> 最终靠 `/data/init.sh` 开机自启机制让 client 脱离 ssh 会话常驻，最干净可靠。

### 验证连接

```bash
# bridge 端看到设备连接：
#   [AppServer] ✅ 已连接: 192.168.1.97:xxxxx
#   client 端日志：✅ 已连接 ws://192.168.1.203:4399
#                  🚗 收到指令: run_shell tts_play.sh '已连接'  ← 音箱会播报"已连接"
#                  🚗 收到指令: start_recording                ← 开始转发麦克风
```

---

## 二、笔记本端：Docker 部署 bridge

### 为什么用 `network_mode: host`

OpenClaw gateway 监听 `127.0.0.1:18789`（`bind=loopback`，只本机）。bridge 在 Docker 桥接网络里访问不到宿主机的 loopback。
用 `network_mode: host` 一举两得：① 容器内 `127.0.0.1` = 宿主机，能连到 gateway；② bridge 的 4399 直接暴露在局域网供音箱连接。

### 部署

```bash
mkdir -p ~/open-xiaoai-bridge/{models,openclaw}
cd ~/open-xiaoai-bridge

# 1. 拉镜像（南大加速，ghcr.io 国内慢）
docker pull ghcr.nju.edu.cn/coderzc/open-xiaoai-bridge:latest

# 2. 模型包（493MB，含 VAD + KWS + ASR）
curl -fL -C - -o models.zip \
  https://github.com/coderzc/open-xiaoai-bridge/releases/download/vad-kws-asr-models/models.zip
unzip -q models.zip -d tmp && mv tmp/models/* models/    # 解压后 models/ 含 silero_vad.onnx / encoder-decoder-joiner / sense-voice 等

# 3. config.py（基于仓库默认改）+ docker-compose.yml（见下）
# 4. 启动
docker compose up -d
```

### docker-compose.yml（host 网络版）

见 [`scripts/docker-compose.yml`](../scripts/docker-compose.yml)。要点：

```yaml
services:
  open-xiaoai-bridge:
    image: ghcr.nju.edu.cn/coderzc/open-xiaoai-bridge:latest
    restart: unless-stopped
    network_mode: host                 # ← 关键
    environment:
      - API_SERVER_ENABLE=1
      - API_SERVER_HOST=0.0.0.0
      - OPENCLAW_ENABLE=1
      - OPEN_XIAOAI_TOKEN=${OPEN_XIAOAI_TOKEN}   # 从同目录 .env 读
    volumes:
      - ./config.py:/app/config.py
      - ./models:/app/core/models
      - ./openclaw:/app/openclaw
```

### config.py 关键改动

本仓库 `config.py` 默认就是为 OpenClaw 场景预设的（唤醒词、路由 hook 都现成），**唯一必改的是注入真实 OpenClaw token**：

```python
# openclaw 段
"url": "ws://127.0.0.1:18789",
"token": "<gateway.auth.token>",     # 从 ~/.openclaw/openclaw.json 的 gateway.auth.token 注入
"session_key": "agent:main:open-xiaoai-bridge",
"input_mode": "xiaoai_asr",          # 见下方"ASR 模式"
"tts_speaker": "xiaoai",             # 原生 TTS（改音色时填豆包音色 ID）
```

token 注入脚本见 [`scripts/setup_bridge.py`](../scripts/setup_bridge.py)（从 openclaw.json 读 token 写进 config.py，避免明文暴露）。

### 启动成功标志

```
[OpenClaw] Connected to ws://127.0.0.1:18789      ← 接上 gateway
[AppServer] ✅ 已启动: "0.0.0.0:4399"              ← 音箱接入口
[VAD]/[KWS]/[ASR] 服务启动                          ← 音频处理就绪
[APIServer] HTTP server started at 0.0.0.0:9092   ← 远程 API
```

---

## 三、ASR 模式：local_asr → xiaoai_asr

OpenClaw 连续对话的语音识别有两种 `input_mode`：

| 模式 | 原理 | 效果 |
|------|------|------|
| `local_asr` | 本地 VAD + SherpaASR（sense_voice） | 远场+噪声下**识别差**（实测把话听歪，agent 都吐槽识别不准） |
| `xiaoai_asr` | 唤醒小爱接管**原生远场 ASR** | 识别精度高（小米优化过），实测整句一字不差 |

**最终选 `xiaoai_asr`**。改 `config.py` 的 `openclaw.input_mode` 后 `docker compose restart`。

---

## 四、远程播报 API（验证下行链路）

```bash
curl -s http://127.0.0.1:9092/api/health
# {"success": true, "data": {"status": "healthy", "speaker_ready": true}}

curl -X POST http://127.0.0.1:9092/api/play/text \
  -H "Content-Type: application/json" \
  -d '{"text": "你好主人，我已经成功接入"}'
# 音箱会说出这句话
```

其他端点：`/api/play/url`、`/api/play/file`、`/api/tts/doubao`、`/api/wakeup`、`/api/interrupt`、`/api/status`。
