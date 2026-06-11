#!/usr/bin/env python3
import json, secrets, os

base = os.path.expanduser("~/open-xiaoai-bridge")
os.chdir(base)

# 1. 读取 OpenClaw gateway token
oc = json.load(open(os.path.expanduser("~/.openclaw/openclaw.json")))
gw_token = oc["gateway"]["auth"]["token"]

# 2. 注入 config.py 的 openclaw.token
cfg = open("config.py").read()
placeholder = '"token": "your_openclaw_token",  # OpenClaw 认证令牌'
replacement = '"token": "%s",  # OpenClaw 认证令牌（自动注入）' % gw_token
assert placeholder in cfg, "未找到 openclaw.token 占位符!"
open("config.py", "w").write(cfg.replace(placeholder, replacement))
print("OK config.py: openclaw.token injected (gw token prefix: %s...)" % gw_token[:4])

# 3. 生成 client 鉴权 token
xiaoai_token = secrets.token_hex(16)
with open(".env", "w") as f:
    f.write("OPEN_XIAOAI_TOKEN=%s\n" % xiaoai_token)
os.chmod(".env", 0o600)
open("CLIENT_TOKEN.txt", "w").write(xiaoai_token + "\n")
print("OK .env: OPEN_XIAOAI_TOKEN generated (prefix: %s...)" % xiaoai_token[:6])

# 4. 写 docker-compose.yml (host 网络)
compose = """services:
  open-xiaoai-bridge:
    image: ghcr.nju.edu.cn/coderzc/open-xiaoai-bridge:latest
    restart: unless-stopped
    network_mode: host
    environment:
      - LOGLEVEL=INFO
      - API_SERVER_ENABLE=1
      - API_SERVER_HOST=0.0.0.0
      - OPENCLAW_ENABLE=1
      - OPEN_XIAOAI_TOKEN=${OPEN_XIAOAI_TOKEN}
    volumes:
      - ./config.py:/app/config.py
      - ./models:/app/core/models
      - ./openclaw:/app/openclaw
    stdin_open: true
    tty: true
"""
open("docker-compose.yml", "w").write(compose)
print("OK docker-compose.yml written (network_mode: host)")
