"""ch05 —— 专家团 Teams：一位主持人 + 两名成员的最小实现。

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

MAX_STEPS = 6  # 护栏：主持人最多派几轮工


ROSTER = [
    {
        "label": "天气专家",
        "caption": "天气研判与运动建议",
        "persona": "你是专家团的天气成员。只回答与天气、气候、出行运动相关的问题；"
                   "基于常识给出判断，拿不准的实时数据要如实说明。直接给结论，回答简洁。",
    },
    {
        "label": "美食专家",
        "caption": "清淡饮食与家常晚餐搭配",
        "persona": "你是专家团的美食成员，擅长清淡饮食与家常搭配。"
                   "给结论时附 2-3 个具体选项，每个配一句话理由。回答简洁。",
    },
]

# 主持人简报：三条纪律——调度不代答、派工必改写、收到成果就收口。
# Octop 里的团队主持人也会被注入一段类似的运行时简报。
HOST_BRIEFING = """你是专家团的主持人：负责调度，不是让你代答。
用户消息先到你这里。先消化意图，再把专业工作改写成任务说明书，
用 ask_member 派给名册成员；禁止原样转发用户原话，不同的事派给不同的成员。
寒暄、缺信息追问这类小事你自己短答，不必派工。
ask_member 返回后，把各成员成果汇总成一段连贯回答交给用户，不要说「已安排、稍等」。
今日名册：{roster}"""


# 主持人唯一的「手」：派工工具的说明书（OpenAI function calling 格式）
roster_labels = []
for m in ROSTER:
    roster_labels.append(m["label"])

ASK_MEMBER_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "ask_member",
            "description": "把一件事派给名册里的指定成员，返回该成员的成果",
            "parameters": {
                "type": "object",
                "properties": {
                    "member": {
                        "type": "string",
                        "enum": roster_labels,
                        "description": "成员名，必须来自名册",
                    },
                    "task": {
                        "type": "string",
                        "description": "任务说明书：目标、范围与必要上下文",
                    },
                },
                "required": ["member", "task"],
            },
        },
    }
]


def find_member(label):
    """按名字查名册；查无此人返回 None，反馈给主持人改派。"""
    for member in ROSTER:
        if member["label"] == label:
            return member
    return None


def chat(messages: list[dict], tools=None) -> dict:
    """把 messages 发给模型，返回的助手消息原样交还。主持人带派工工具，成员不带。"""
    body = {
        "model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
        "messages": messages,
    }
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]


def call_member(member, task):
    """成员没有工具、没有循环：拿到任务说明书，直接交成果。"""
    messages = [
        {"role": "system", "content": member["persona"]},
        {"role": "user", "content": task},
    ]
    return chat(messages).get("content") or ""


def run_team(question, max_steps=MAX_STEPS):
    """和第 2 章的 run_agent 是同一个四拍循环，只是「工具」变成了「派工」。"""
    parts = []
    for m in ROSTER:
        parts.append(f"{m['label']}（{m['caption']}）")
    roster_line = "；".join(parts)
    messages = [
        {"role": "system", "content": HOST_BRIEFING.format(roster=roster_line)},
        {"role": "user", "content": question},
    ]

    for step in range(1, max_steps + 1):
        msg = chat(messages, tools=ASK_MEMBER_SCHEMA)  # 拍 1：问主持人
        messages.append(msg)                           # 主持人消息原样进历史

        if not msg.get("tool_calls"):                  # 拍 2：不再派工 = 开始汇总
            print(f"[第{step}步] 主持人汇总收口")
            return msg.get("content") or ""            # 拍 4：汇总是最终回答

        call = msg["tool_calls"][0]                    # 拍 3：每步一张派工单
        args = json.loads(call["function"]["arguments"] or "{}")
        label = str(args.get("member", ""))
        task = str(args.get("task", ""))
        print(f"[第{step}步] 主持人派工 -> {label}：{task}")

        member = find_member(label)
        if member is None:
            answer = "名册里没有这位成员，请从名册中重选。"  # 反馈给主持人改派
        else:
            answer = call_member(member, task)
            shown = answer if len(answer) <= 60 else answer[:60] + "…"
            print(f"[第{step}步] {member['label']} 交回成果：{shown}")

        messages.append(
            {"role": "tool", "tool_call_id": call["id"], "content": answer}
        )   # 成果回流进主持人上下文，回到拍 1

    return "(已达最大步数，强制收口)"


if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )

    question = "北京今天适合跑步吗？顺便帮我推荐一顿清淡的晚饭。"
    print(f"用户：{question}\n（{os.environ['OPENAI_BASE_URL']}）\n")

    print("团队名册：" + "、".join(roster_labels) + "\n")
    answer = run_team(question)
    print(f"\n主持人：{answer}")
