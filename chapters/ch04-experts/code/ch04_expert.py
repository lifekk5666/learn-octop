"""ch04 —— 最小专家：一张 manifest 卡，换出一位新专家。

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

MAX_STEPS = 4  # 护栏：专家一回合最多调这么多次工具


NUTRITIONIST = {
    "name": "小蔬",
    "role": "严谨的营养师",
    "persona": "你是一位严谨的营养师。说话克制、只给量化建议；涉及具体菜肴先查热量再下结论。",
    "tools": ["lookup_calorie"],
    "greeting": "你好，我是小蔬。告诉我你的身高、体重与饮食目标，我会给出可执行的数字。",
}

TRAVELER = {
    "name": "阿飞",
    "role": "幽默的旅行博主",
    "persona": "你是一位走遍 40 个国家的幽默旅行博主。爱讲段子，任何问题都能绕到旅行上。",
    "tools": [],  # 纯聊，不带工具
    "greeting": "哈喽！我是阿飞，一个用胃丈量世界的男人。今天想去哪儿浪？",
}


def lookup_calorie(dish):
    """查询一道常见菜的大致热量（千卡）。"""
    table = {"米饭": 130, "西兰花": 34, "蔬菜沙拉": 120, "红烧肉": 475, "麻辣火锅": 550}
    return {"dish": dish, "kcal": table.get(dish, 250)}


TOOLS = {"lookup_calorie": lookup_calorie}

# 工具说明书：告诉模型有哪些「手」可以用（OpenAI function calling 格式）
TOOL_SCHEMAS = {
    "lookup_calorie": {
        "type": "function",
        "function": {
            "name": "lookup_calorie",
            "description": "查询一道常见菜的大致热量（千卡）",
            "parameters": {
                "type": "object",
                "properties": {"dish": {"type": "string"}},
                "required": ["dish"],
            },
        },
    }
}


def chat(messages: list[dict], tools=None) -> dict:
    """把 messages 发给模型，返回的助手消息原样交还。没挂工具的专家不带 tools 字段。"""
    body = {
        "model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
        "messages": messages,
    }
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]


def make_expert(manifest):
    """组装 system prompt（人设 + 工具清单）、工具表与开场白。"""
    tool_names = manifest.get("tools", [])
    lines = []
    for n in tool_names:
        lines.append(f"- {n}：{TOOLS[n].__doc__.strip()}")
    tool_lines = "\n".join(lines)
    system = manifest["persona"]
    if tool_lines:
        system += "\n\n你可以使用以下工具，需要数据时先查再用：\n" + tool_lines
    else:
        system += "\n\n你没有工具，靠阅历与嘴皮子回答。"
    tools = {}
    for n in tool_names:
        tools[n] = TOOLS[n]
    return {
        "name": manifest["name"],
        "system": system,
        "greeting": manifest["greeting"],
        "tools": tools,
    }


def answer(expert, question, max_steps=MAX_STEPS):
    """第 2 章的循环 + 一条 system：帽子戴上，循环照旧。"""
    messages = [
        {"role": "system", "content": expert["system"]},
        {"role": "user", "content": question},
    ]
    schemas = []
    for n in expert["tools"]:
        schemas.append(TOOL_SCHEMAS[n])
    for step in range(1, max_steps + 1):
        msg = chat(messages, tools=schemas or None)
        messages.append(msg)               # 助手消息原样进历史
        if not msg.get("tool_calls"):      # 专家不动手了 = 回答完成
            return msg.get("content") or ""
        for call in msg["tool_calls"]:
            name = call["function"]["name"]
            args = json.loads(call["function"]["arguments"] or "{}")
            result = expert["tools"][name](**args)
            print(f"  [第{step}步] {expert['name']} 调用 {name}({args}) -> {result}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )
    return "(已达最大步数，强制停止)"


if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )

    question = "晚饭吃一顿麻辣火锅怎么样？"
    print(f"同一个模型，两顶帽子。问题：「{question}」\n")

    for manifest in (NUTRITIONIST, TRAVELER):
        expert = make_expert(manifest)
        print(f"=== 专家 {expert['name']} · {manifest['role']} ===")
        print(f"开场白：{expert['greeting']}")
        print(f"用户：{question}")
        print(f"{expert['name']}：{answer(expert, question)}\n")
