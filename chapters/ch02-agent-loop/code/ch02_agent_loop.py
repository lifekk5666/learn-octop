"""ch02 —— 最小 Agent Loop：思考 -> 调工具 -> 看结果 -> 继续思考。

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

MAX_STEPS = 8  # 防失控护栏：循环最多转这么多圈


def get_weather(city):
    """教学桩：返回固定数据；真实项目里这里换成 HTTP 请求。"""
    return {"city": city, "weather": "晴", "temp_c": 18, "wind": "3级"}


TOOLS = {"get_weather": get_weather}

# 工具说明书：告诉模型有哪些「手」可以用（OpenAI function calling 格式）
TOOL_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询某个城市今天的天气",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string"}},
                "required": ["city"],
            },
        },
    }
]


def chat(messages: list[dict]) -> dict:
    """把 messages 发给模型，返回助手消息（原样交还，不做格式转换）。"""
    body = json.dumps(
        {
            "model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
            "messages": messages,
            "tools": TOOL_SCHEMA,
        }
    ).encode()
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]


def run_agent(user_question, tools, max_steps=MAX_STEPS):
    """核心只有这一个 for 循环，每圈固定四拍；何时停由模型决定。"""
    messages = [{"role": "user", "content": user_question}]

    for step in range(1, max_steps + 1):
        msg = chat(messages)    # 拍 1：问模型
        messages.append(msg)    #       助手消息原样进历史

        if not msg.get("tool_calls"):   # 拍 4：模型不动手了 = 任务结束
            return msg.get("content") or ""

        for call in msg["tool_calls"]:  # 拍 2：模型想动手
            name = call["function"]["name"]
            args = json.loads(call["function"]["arguments"] or "{}")
            result = tools[name](**args)        # 拍 3：执行工具
            print(f"[第{step}步] {name}({args}) -> {result}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )   # 结果喂回上下文，回到拍 1

    return "(已达最大步数，强制停止)"


if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )

    question = "北京今天适合跑步吗？"
    print(f"用户：{question}\n")
    print(f"Agent：{run_agent(question, TOOLS)}")
