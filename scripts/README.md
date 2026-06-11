# scripts · 实际用到的脚本

> 这些是改造过程中实际运行的脚本（已脱敏：不含明文 token/密钥，均从文件读取）。
> 路径里的 IP（音箱 192.168.1.97 / 笔记本 192.168.1.203）按你自己环境替换。

| 脚本 | 用途 | 运行位置 |
|------|------|----------|
| `flash-lx06.sh` | LX06 刷机（Linux，khadas Amlogic `update` 工具，自动捕获烧录窗口→刷 system0） | 笔记本，`sudo` |
| `install_client.sh` | 在音箱写 server.txt/token.txt + 下载 ARMv7 client 二进制 | 笔记本（跳 ssh 到音箱） |
| `setup_bridge.py` | 从 `~/.openclaw/openclaw.json` 注入 gateway token 到 config.py，生成 `.env`(OPEN_XIAOAI_TOKEN) 和 host 网络的 docker-compose.yml | 笔记本 `~/open-xiaoai-bridge/` |
| `docker-compose.yml` | bridge 部署（`network_mode: host`，挂 config.py/models/openclaw） | 笔记本 |
| `switch_asr.py` | 把 openclaw.input_mode 从 `local_asr` 改 `xiaoai_asr`（识别更准） | 笔记本 |
| `rename_to_xiaoliu.py` | 把唤醒词「龙虾」全局改名「小六」（config.py 15 处 + keywords.txt 加 `小 六 :2.5 #0.12 @小六`） | 笔记本 |
| `enable_exec.py` | 把 exec-approvals.json 的 defaults/agents.main 设为 `security:full`（**注意**：exec 实际执行未跑通，见踩坑记录坑 12） | 笔记本 |

## 依赖说明

- `flash-lx06.sh` 需要同目录有 `update`（khadas linux-x86）、`lib/libusb-0.1.so.4`、`LX06_1.94.13_patched.squashfs`。
- python 脚本无第三方依赖（标准库）。
- ⚠️ `enable_exec.py` 改 OpenClaw 配置有风险，改前已自动备份 `*.bak.beforefull`；改后务必验证 gateway `systemctl --user is-active` + 18789 监听。
