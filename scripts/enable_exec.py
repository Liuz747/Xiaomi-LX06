#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, os, shutil
home = os.path.expanduser("~")

full = {"security": "full", "ask": "off", "askFallback": "full", "autoAllowSkills": False}

# 1. exec-approvals.json — host-local 审批策略
eap = home + "/.openclaw/exec-approvals.json"
shutil.copy(eap, eap + ".bak.beforefull")
d = json.load(open(eap, encoding="utf-8"))
d["defaults"] = {**d.get("defaults", {}), **full}
agents = d.setdefault("agents", {})
agents["main"] = {**agents.get("main", {}), **full, "allowlist": []}
json.dump(d, open(eap, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("OK exec-approvals.json: defaults+agents.main = full/ask:off/askFallback:full")

# 2. openclaw.json — tools.exec 策略
ocj = home + "/.openclaw/openclaw.json"
shutil.copy(ocj, ocj + ".bak.beforefull")
o = json.load(open(ocj, encoding="utf-8"))
o.setdefault("tools", {})["exec"] = {"mode": "full", "host": "gateway", "security": "full", "ask": "off"}
json.dump(o, open(ocj, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("OK openclaw.json: tools.exec = full/ask:off")
print("备份: exec-approvals.json.bak.beforefull, openclaw.json.bak.beforefull")
