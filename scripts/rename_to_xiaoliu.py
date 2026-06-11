#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
base = os.path.expanduser("~/open-xiaoai-bridge")

# 1. config.py: 龙虾 -> 小六 全局（唤醒词、播报语、召唤/让/告诉指令、路由）
cfgp = base + "/config.py"
cfg = open(cfgp, encoding="utf-8").read()
n = cfg.count("龙虾")
cfg = cfg.replace("龙虾", "小六")
# 唤醒词列表里"你好小六/小六你好"两条 -> 合并为单一"小六"（用户只要两字）
cfg = cfg.replace('"你好小六",\n            "小六你好",', '"小六",')
open(cfgp, "w", encoding="utf-8").write(cfg)
print("config.py: 龙虾->小六 共 %d 处；唤醒词改为两字'小六'" % n)

# 2. keywords.txt: 删除龙虾行，新增'小 六 @小六'
kwp = base + "/models/keywords.txt"
lines = open(kwp, encoding="utf-8").read().splitlines()
kept = [l for l in lines if "龙虾" not in l and l.strip()]
removed = len(lines) - len([l for l in lines if l.strip()]) + (len([l for l in lines if l.strip()]) - len(kept))
removed = len([l for l in lines if "龙虾" in l])
kept.append("小 六 @小六")
open(kwp, "w", encoding="utf-8").write("\n".join(kept) + "\n")
print("keywords.txt: 删除 %d 行龙虾，新增 '小 六 @小六'" % removed)
print("--- 新 keywords.txt ---")
print(open(kwp, encoding="utf-8").read())
