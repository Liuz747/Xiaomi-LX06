#!/usr/bin/env python3
import os
os.chdir(os.path.expanduser("~/open-xiaoai-bridge"))
cfg = open("config.py").read()
anchor = '#   - "xiaoai_asr": 实验链路，唤醒小爱后接管原生 ASR 结果给 OpenClaw\n        "input_mode": "local_asr",'
new    = '#   - "xiaoai_asr": 实验链路，唤醒小爱后接管原生 ASR 结果给 OpenClaw\n        "input_mode": "xiaoai_asr",'
assert anchor in cfg, "未找到 openclaw.input_mode 锚点"
open("config.py", "w").write(cfg.replace(anchor, new))
print("OK: openclaw.input_mode -> xiaoai_asr")
