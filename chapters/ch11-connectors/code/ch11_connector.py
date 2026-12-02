"""ch11 —— 连接器：把一个真实的 HTTP API 包装成 agent 工具。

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

MAX_STEPS = 8  # 防失控护栏：循环最多转这么多圈


TENCENT_DOCS_MCP = "https://docs.qq.com/openapi/mcp"
TENCENT_DOCS_TOKEN = os.environ.get("TENCENT_DOCS_TOKEN", "").strip()
SESSION_ID = ""  # 服务端发的「访客卡」，第一次响应后才有


def _json_or_sse(raw):
    """MCP 有时回 JSON，有时回 SSE；两种都拆成字典。"""
    if "data:" in raw:  # SSE 每行长这样：data: {...}，取最后一条
        raw = [line[5:] for line in raw.splitlines() if line.startswith("data:")][-1]
    return json.loads(raw) if raw.strip() else {}


def _post(payload):
    """MCP 的每个请求都长一个样：拼头 → 发出去 → 拆包。"""
    global SESSION_ID
    headers = {"Content-Type": "application/json",
               "Accept": "application/json, text/event-stream",
               "Authorization": "Bearer " + TENCENT_DOCS_TOKEN}
    if SESSION_ID:
        headers["Mcp-Session-Id"] = SESSION_ID
    req = urllib.request.Request(TENCENT_DOCS_MCP, method="POST",
                                 data=json.dumps(payload).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        SESSION_ID = resp.headers.get("Mcp-Session-Id") or SESSION_ID
        return _json_or_sse(resp.read().decode())


def call_tool(name, arguments):
    """一次完整的工具调用：握手 → 报到 → 点单。"""
    _post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
           "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                      "clientInfo": {"name": "learn-octop", "version": "0.1"}}})
    _post({"jsonrpc": "2.0", "method": "notifications/initialized"})
    reply = _post({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                   "params": {"name": name, "arguments": arguments}})
    if reply.get("error"):
        raise RuntimeError(reply["error"].get("message", "MCP 调用失败"))
    return [p.get("text", "") for p in reply.get("result", {}).get("content", [])
            if p.get("type") == "text"]


def _pick_docs(node):
    """不看层级一路往下扫，收下所有「有标题又有链接」的字典。"""
    docs = []
    if isinstance(node, dict):
        title = node.get("title") or node.get("file_name") or node.get("name")
        url = node.get("url") or node.get("file_url") or node.get("link")
        if title and url:
            docs.append({"title": title, "url": url})
        node = list(node.values())  # 再往下钻一层
    if isinstance(node, list):
        for item in node:
            docs += _pick_docs(item)
    return docs


OFFLINE_DOCS = [
    {"title": "Q3 业务复盘（离线演示）", "url": "https://docs.qq.com/doc/DEMO_Q3"},
    {"title": "周报模板 v2（离线演示）", "url": "https://docs.qq.com/doc/DEMO_WEEKLY"},
]


def search_my_docs(keyword):
    """连接器本体：给一个关键词，换回腾讯文档里的条目。"""
    if not TENCENT_DOCS_TOKEN:  # 没配 Token：走离线数据，示例随时能跑
        print("[连接器] 未配置 TENCENT_DOCS_TOKEN，返回离线演示数据")
        return {"docs": OFFLINE_DOCS}
    try:
        texts = call_tool("manage.search_file", {"search_key": keyword})
        parsed = [json.loads(t) for t in texts if t.strip().startswith(("{", "["))]
        docs = _pick_docs(parsed)[:5]  # 最多五条，够模型用了
        print(f"[连接器] search_file('{keyword}') -> {len(docs)} 条")
        return {"docs": docs} if docs else {"docs": [], "note": "接口通了，但没解析到标题和链接"}
    except Exception as exc:  # 失败也必须是一句模型能读懂的话
        print(f"[连接器] 腾讯文档不可达（{type(exc).__name__}），返回降级结果")
        return {"error": f"腾讯文档暂时不可达：{type(exc).__name__}",
                "hint": "请如实告诉用户没查到，不要编造文档标题或链接。"}


TOOLS = {"search_my_docs": search_my_docs}


TOOL_SCHEMA = [{
    "type": "function",
    "function": {
        "name": "search_my_docs",
        # 纪律一：描述写给模型看。它读这几行字决定「用不用、怎么用」。
        "description": (
            "在用户自己的腾讯文档里按关键词搜文档，返回标题和链接。"
            "用户问「帮我找找我的文档」「我写过的那份资料」时调用；"
            "通用知识、闲聊不要调用。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "搜索关键词，如「三季度复盘」"},
            },
            "required": ["keyword"],
        },
    },
}]


def chat(messages, tools=None):
    """第 2 章的模型入口：给一段历史，回一条助手消息。"""
    body = {"model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"), "messages": messages}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "not-needed")},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]


def run_agent(question, tools, schemas):
    """第 2 章的四拍循环，一字未改——变的只是工具表里多了一件真家伙。"""
    messages = [{"role": "user", "content": question}]

    for _ in range(6):                       # 最多来回六趟，防止死循环
        msg = chat(messages, tools=schemas)  # 拍 1：问模型下一步干什么
        messages.append(msg)                 # 助手消息原样进历史
        if not msg.get("tool_calls"):        # 拍 2：没有工具调用 -> 最终回答
            return msg.get("content") or ""

        for call in msg["tool_calls"]:       # 拍 3：连接器发真实的 HTTP 请求
            args = json.loads(call["function"]["arguments"] or "{}")
            print(f"[Agent] 点单：{call['function']['name']}({args})")
            result = tools[call["function"]["name"]](**args)
            print(f"[Agent] 收到：{result}")
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result, ensure_ascii=False)})

    return "(已达最大步数，强制停止)"


if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit("请先设置 OPENAI_BASE_URL（OpenAI 兼容地址，本地 Ollama 是 http://localhost:11434/v1）")
    if not TENCENT_DOCS_TOKEN:
        print("提示：没设 TENCENT_DOCS_TOKEN，本次用离线演示数据。\n")

    questions = [
        "帮我在腾讯文档里找找「三季度复盘」相关的资料，把标题和链接列出来。",
        "法国的首都是哪里？",
    ]
    for i, question in enumerate(questions, 1):
        print(f"问题 {i}：{question}")
        print(f"\nAgent：{run_agent(question, TOOLS, TOOL_SCHEMA)}\n")
