"""tools/verify_chapters.py — 校验每章「可运行示例」：拼装 -> py_compile -> 行数声称。

用法：python tools/verify_chapters.py（任意目录均可运行，路径按仓库根解析）

规则：
- 只抓裸 ```python 围栏；带后缀的参考代码块（如 ```python 参考）自动跳过；
- 每章骨架（docstring / import / UTF-8 护栏 / 常量）内置在本文件 DATA 表，
  与章内「文件头在正文中省略，自己拼文件时补上」的说法一一对应；
- ch02 的 8 块中只有 4 块属于最终文件，按 select 标记挑选；
  其余章的全部块按正文顺序拼装；
- 章内「完整文件 N 行」为精确声称；「约 N 行」按 ±15% 容差；
  「一百来行」这类模糊表述不参与行数核对（只编译）。
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS = ROOT / "chapters"

BLOCK = re.compile(r"```python\n(.*?)```", re.S)
CLAIM = re.compile(r"完整文件(约)?\s*(\d+)\s*行")

DATA = {
    "ch02-agent-loop.md": {
        "blocks": 8,
        "select": ['TOOL_SCHEMA =', 'def chat(', 'def run_agent(', 'if __name__ == "__main__":'],
        "skeleton": '''"""ch02 —— 最小 Agent Loop：思考 -> 调工具 -> 看结果 -> 继续思考。

    用户问题 ─> LLM ─> 有 tool_calls? ─是─> 执行工具 ─┐
                ^                                    │
                └───────── 结果喂回 messages[] <──────┘
                否 → content 就是最终回答，循环结束

纯标准库，无第三方依赖。这个循环是整套教程的地基：后面各章的专家、
专家团、知识库、cron，都是往 messages 塞「原料」、往工具表挂「手」。
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MAX_STEPS = 8  # 防失控护栏：循环最多转这么多圈'''
    },
    "ch03-sessions-and-threads.md": {
        "blocks": 6,
        "select": None,
        "skeleton": '''"""ch03 —— 会话与多用户：每个对话都是一间独立的房间。

    客人 A ──→ 登记簿 ──→ thr_5c2f… 房：只载入 A 的流水账 ──→ 问模型
    客人 B ──→ 登记簿 ──→ thr_9f3c… 房：只载入 B 的流水账 ──→ 问模型
                          两间房互不可见；reset 退房换新，旧账封存

纯标准库，无第三方依赖。登记簿记「谁住哪间房」（session_key → thread_id），
流水账按房逐行追加（rooms/<房号>.jsonl）；模型 API 本身毫无记忆，
「连续」与「隔离」全部来自这两本账：每轮只把一间房的历史发给模型。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import urllib.request
import uuid

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")'''
    },
    "ch04-experts.md": {
        "blocks": 6,
        "select": None,
        "skeleton": '''"""ch04 —— 最小专家：一张 manifest 卡，换出一位新专家。

    同一个 LLM ── 换上「营养师」的卡 ──→ 严谨营养师：先查热量再下结论
              ── 换上「旅行博主」的卡 ──→ 幽默博主：靠阅历与嘴皮子直接开聊

纯标准库，无第三方依赖。专家不是另一个模型，而是同一模型的另一份配置。
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MAX_STEPS = 4  # 护栏：专家一回合最多调这么多次工具'''
    },
    "ch05-expert-teams.md": {
        "blocks": 6,
        "select": None,
        "skeleton": '''"""ch05 —— 专家团 Teams：一位主持人 + 两名成员的最小实现。

    用户 ──→ 主持人（只调度，不代答） ──任务单──→ 天气专家 / 美食专家
             ↑__________成果回流，汇总收口__________|

纯标准库，无第三方依赖。与第 2 章的单体 Agent 相比只多了一层「分工」：
主持人的「手」不再查天气、算配比，而是一件派工工具 ask_member——
把改写后的任务说明书交给名册里的成员，成员各自带着 persona 独立作答。
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MAX_STEPS = 6  # 护栏：主持人最多派几轮工'''
    },
    "ch06-subagents-and-delegation.md": {
        "blocks": 7,
        "select": None,
        "skeleton": '''"""ch06 —— 子智能体与委派：把子任务交给一间空屋子，主屋保持整洁。

    你（主 agent · 客厅）              工人（子 agent · 空屋子）
       │  ── 一张任务纸条 ──────────→  │
       │                              │ 全新上下文，从零开始
       │  ←── 一张结论纸条 ─────────  │

纯标准库，无第三方依赖。主 agent 只拍三拍——拆解、委派（task）、汇总；
两位子 agent 各自拿一份全新的 messages[] 干活，全程互不可见，
只有结论回到主屋。每一步打印上下文账本（条数 / 字数），用数字证明隔离是真的。
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REFINE_PROMPT = "继续打磨上一轮产出：更具体、更精炼，直接输出最终版，不要解释过程。"'''
    },
    "ch07-skills-and-plugins.md": {
        "blocks": 12,
        "select": None,
        "skeleton": '''"""ch07 —— 技能与插件：能力靠声明接入，靠路由执行。

一位助理同时挂四种行头：内置工具 now、技能「跑步顾问」（SKILL.md 整本进 system）、
插件 get_weather（plugin.yaml + setup(ctx) 落盘装载）、官方文件 MCP 服务器（npx 拉起）。
四路汇成同一张菜单，模型按名字点单，分发层路由到真实执行处。
"""'''
    },
    "ch08-knowledge-base-rag.md": {
        "blocks": 11,
        "select": None,
        "skeleton": '''"""ch08 —— 最小 RAG：先去「档案室」找资料，再开口回答。

纯标准库。入库（离线一次）：文档 -> 切块 -> embedding -> 向量库；
检索（每次提问）：问题 -> embedding -> 向量召回 -> 重排 -> 图谱扩边 -> 拼 prompt。
"""

from __future__ import annotations

import json
import math
import os
import sys
import urllib.request

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TOP_K = 4  # 最终拼进 prompt 的块数；重排前先多捞候选
MAX_FACTS = 8  # 图谱事实最多注入几条（源码 MAX_FACTS）'''
    },
    "ch09-memory.md": {
        "blocks": 7,
        "select": None,
        "skeleton": '''"""ch09 —— 记忆：模型没记性，系统给它记性。
第 1 轮 LLM 提炼偏好入库，第 2 轮召回注入——对应源码管线：捕获->提炼->转正->召回。
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from pathlib import Path

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MEMORY_PATH = Path(__file__).with_name("ch09_memory_store.json")'''
    },
    "ch10-channels.md": {
        "blocks": 8,
        "select": None,
        "skeleton": '''"""ch10 —— 通道：一对方向相反的适配器，把同一个 agent 接进微信与飞书。

微信发「item_list + 用户 ID，只认纯文本」，飞书发「content JSON + open_id，
渲染 Markdown」：适配器归一化后投进同一个队列，Agent 用真实 LLM 回答，
再经出站适配按各通道能力推回。
"""

from __future__ import annotations

import json
import os
import queue
import sys
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SYSTEM_PROMPT = "你是接入多个 IM 通道的助手。回答保持简洁，100 字以内。"'''
    },
    "ch11-connectors.md": {
        "blocks": 7,
        "select": None,
        "skeleton": '''"""ch11 —— 连接器：把一个真实的 HTTP API 包装成 agent 工具。

纯标准库，无第三方依赖。本章把 wttr.in 的公开 JSON 天气接口（无需密钥）
包装成一件工具交给真实模型按需调用。模型只看得见「说明书」（schema），
真正发 HTTP 请求的是连接器函数——模型输出意图，代码执行意图。
若网络不可达，工具返回带错误信息的降级结果，循环照常跑完。
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MAX_STEPS = 8  # 防失控护栏：循环最多转这么多圈'''
    },
    "ch12-automation-cron.md": {
        "blocks": 7,
        "select": None,
        "skeleton": '''"""ch12 —— 最小调度器：一张任务表 + 每秒扫描，到点让模型主动开口。

纯标准库，无第三方依赖。自动化只有三样东西：触发器（什么时候）、
提示词（说什么）、投递目标（送到哪）。这一版把「投递」简化成打印到
终端；在 Octop 里，同一个位置换成了通道会话，消息走的是和用户聊天
完全相同的出口。
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.request

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DEADLINE_SECONDS = 15  # 演示总时长：扫描循环跑满这么久后总控退出'''
    },
    "ch13-acp-protocol.md": {
        "blocks": 8,
        "select": ['def send(payload)', 'def call(req_id, method, params)', 'def handle(msg)', 'def text_of(content)', 'def main()'],
        "skeleton": '''"""ch13 —— 迷你 ACP 宿主：stdin/stdout 上的 JSON-RPC，指挥本机 opencode。"""'''
    },
    "ch14-multiuser-and-security.md": {
        "blocks": 8,
        "select": None,
        "skeleton": '''"""ch14 —— 极简安全层：HMAC 令牌 + 角色判定 + 工具前的权限闸门。

纯标准库，无第三方依赖。同一份请求、同一个 agent、两种身份各跑一遍：
admin 走 yolo 直接放行，member 走 ask 被闸门拦下来等人工批 y/n。
安全层（令牌 / 闸门 / 留痕）是纯代码，不联网、不问模型——入口先跑一段自检。
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
import time
import urllib.request

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# 签名密钥：只有服务器知道。生产环境从密钥库 / 环境变量取，绝不写进代码仓库
SECRET = b"octop-learn-ch14-demo-secret"'''
    },
    "ch15-mini-octop.md": {
        "blocks": 12,
        "select": None,
        "skeleton": '''"""ch15 —— Mini-Octop 总装：把前几章的零件拼成一台会干活的机器。

纯标准库，无第三方依赖。多会话（/new /switch）· 换专家（/expert）·
工具（天气/便签/记忆检索）· 长期记忆（回合后提炼、下轮注入）·
interval 提醒（后台线程到点开口）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

STORE_PATH = Path(__file__).with_name("ch15_mini_octop_store.json")'''
    },
}


def blocks_of(text):
    text = text.replace("\r\n", "\n")
    return BLOCK.findall(text)


def assemble(name, spec, blocks):
    picked = [b.rstrip("\n") for b in blocks]
    if spec["select"]:
        chosen = []
        for marker in spec["select"]:
            for b in picked:
                if marker in b:
                    chosen.append(b)
                    break
            else:
                raise SystemExit(f"[{name}] 找不到含 {marker!r} 的代码块")
        picked = chosen
    return spec["skeleton"] + "\n\n\n" + "\n\n\n".join(picked) + "\n"


def main():
    failures = 0
    for name, spec in DATA.items():
        path = CHAPTERS / name
        text = path.read_text(encoding="utf-8")
        problems = []

        blocks = blocks_of(text)
        if len(blocks) != spec["blocks"]:
            problems.append(f"块数不符：期望 {spec['blocks']}，实际 {len(blocks)}")

        assembled = assemble(name, spec, blocks)
        try:
            compile(assembled, name, "exec")
            compiled = "py_compile 通过"
        except SyntaxError as exc:
            problems.append(f"py_compile 失败：{exc}")

        actual = len(assembled.splitlines())
        claim = CLAIM.search(text)
        if claim is None:
            note = "无行数声称，跳过行数核对" if "一百来行" not in text else "模糊声称（一百来行），只编译"
        else:
            claimed = int(claim.group(2))
            fuzzy = bool(claim.group(1))
            if fuzzy:
                ok = abs(actual - claimed) <= max(10, claimed * 15 // 100)
            else:
                ok = actual == claimed
            note = f"声称 {claim.group(0).strip()}，实测 {actual} 行"
            if not ok:
                problems.append(f"行数声称不符：声称 {claimed}，实测 {actual}")

        if problems:
            failures += 1
            print(f"[{name}] FAIL  （{compiled}）")
            for p in problems:
                print(f"    - {p}")
        else:
            print(f"[{name}] OK    {compiled} · 块数 {len(blocks)} · {note}")

    print(f"\n共核对 {len(DATA)} 章，失败 {failures} 章。")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
