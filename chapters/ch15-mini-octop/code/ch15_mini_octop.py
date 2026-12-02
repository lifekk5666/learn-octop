"""ch15 —— Mini-Octop 总装：把前几章的零件拼成一台会干活的机器。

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

STORE_PATH = Path(__file__).with_name("ch15_mini_octop_store.json")


# ------- 第 1 块：专家卡 + 会话注册表（第 3、4 章的两块积木） -------
PERSONAS = {
    "xiaoba": {"name": "小八", "tools": ["get_weather", "add_note", "list_notes", "search_memory"],
               "persona": "你是小八，贴心的万能管家。回答简短、先给结论；涉及天气、便签、记忆里的信息时先查工具再回答。",
               "greeting": "你好，我是小八。吩咐的事我来办，要紧的事我替你记着。"},
    "afei": {"name": "阿飞", "tools": [],
             "persona": "你是阿飞，走遍 40 个国家的幽默旅行博主。爱讲段子，任何问题都能绕到旅行上；没有工具，靠阅历与嘴皮子回答。",
             "greeting": "哈喽！我是阿飞，一个用胃丈量世界的男人。今天想去哪儿浪？"},
}


def load_state():
    """启动时读回落盘；文件不存在就当一切从零开始。"""
    if STORE_PATH.exists():
        return json.loads(STORE_PATH.read_text(encoding="utf-8"))
    return {"threads": {}, "notes": [], "memory": []}


def save_state(state):
    """教学版全量覆盖；真实系统按 thread 增量追加。"""
    STORE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def get_or_create(state, thread_id):
    """查到复用，查不到开新房。"""
    return state["threads"].setdefault(thread_id, {"expert": "xiaoba", "messages": []})


# ------- 第 2 块：工具表 —— 天气 / 便签 / 记忆检索（第 2 章：Agent 的「手」） -------
def get_weather(city):
    """教学桩：真实项目里换成 HTTP 请求。"""
    return {"city": city, "weather": "晴", "temp_c": 18, "wind": "3级"}


SCHEMAS = [
    {"type": "function", "function": {
        "name": "get_weather", "description": "查询某城市今天的天气",
        "parameters": {"type": "object",
                       "properties": {"city": {"type": "string"}},
                       "required": ["city"]}}},
    {"type": "function", "function": {
        "name": "add_note", "description": "记一条便签",
        "parameters": {"type": "object",
                       "properties": {"text": {"type": "string"}},
                       "required": ["text"]}}},
    {"type": "function", "function": {
        "name": "list_notes", "description": "查看全部便签",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "search_memory", "description": "在长期记忆库检索用户的已知事实",
        "parameters": {"type": "object",
                       "properties": {"query": {"type": "string"}},
                       "required": ["query"]}}},
]


# 模块级账本：所有工具直接读写它，不用闭包、不用层层传参
STATE = {"threads": {}, "notes": [], "memory": []}


def add_note(text):
    """记一条便签（工具直接读写模块级账本）。"""
    STATE["notes"].append(text)
    save_state(STATE)
    return {"ok": True, "total": len(STATE["notes"])}


def list_notes():
    """查看全部便签。"""
    return {"notes": list(STATE["notes"])}


def search_memory(query):
    """在长期记忆库检索用户的已知事实。"""
    return {"facts": recall(STATE, query)}


TOOLS = {"get_weather": get_weather, "add_note": add_note,
         "list_notes": list_notes, "search_memory": search_memory}

SCHEMAS_BY_NAME = {}
for s in SCHEMAS:
    SCHEMAS_BY_NAME[s["function"]["name"]] = s


# ------- 第 3 块：记忆 —— 召回 + 提炼（第 9 章的同款零件） -------
def overlap(query, text):
    """query 与 text 有多少个两字片段重合——中文没有空格，滑窗两字当「词」用。"""
    hits = 0
    for i in range(len(query) - 1):
        if query[i:i + 2] in text:
            hits += 1
    return hits


def recall(state, query, limit=3):
    """召回：命中的记忆按重合度从高到低排，取前 limit 条（第 9 章同款零件）。"""
    scored = []
    for m in state["memory"]:
        score = overlap(query, m["assertion"])
        if score > 0:
            scored.append((score, m["assertion"]))
    scored.sort(reverse=True)  # 重合多的排前面
    hits = []
    for score, text in scored[:limit]:
        hits.append(text)
    return hits


EXTRACT_PROMPT = """你是记忆管家。从对话流水账里提炼「值得长期记住的稳定事实」，忽略寒暄闲聊。
只输出 JSON 数组，每条形如 {"text": "用户对花生过敏"}，text 必须保留否定词。

对话流水账：
{dialogue}"""


def _strip_fences(text):
    """容忍模型把 JSON 包进代码围栏：只截取首个 [ 到最后一个 ]。"""
    start, end = text.find("["), text.rfind("]")
    if end <= start:
        return []
    return text[start:end + 1]


def extract_candidates(state, user_text, reply):
    """提炼 + 转正：LLM 从流水账挑事实，去重入库落盘；失败静默跳过。"""
    dialogue = f"用户：{user_text}\n助手：{reply}"
    try:
        raw = chat([{"role": "user",
                     "content": EXTRACT_PROMPT.replace("{dialogue}", dialogue)}])["content"]
        items = json.loads(_strip_fences(raw))
    except Exception:
        return  # 提炼失败绝不影响聊天主流程
    known = set()
    for m in state["memory"]:
        known.add(m["assertion"])
    fresh = []
    for it in items:
        text = str(it.get("text", "")).strip() if isinstance(it, dict) else ""
        if text and text not in known:
            fresh.append(text)
    if fresh:
        for t in fresh:
            state["memory"].append({"assertion": t})
        save_state(state)
        print(f"（记忆管家：本轮记下 {len(fresh)} 条 —— " + " / ".join(fresh) + "）")


# ------- 第 4 块：chat —— OpenAI 兼容入口（第 2 章同款） -------
def chat(messages, tools=None):
    """与第 2 章同一个模型入口：发什么历史，回什么助手消息，原样交还。"""
    body = {"model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
            "messages": messages}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]


# ------- 第 5 块：总装 —— 一轮全流程（②⑥ 零件 + ⑤ 四拍循环）-------
def agent_turn(state, thread_id, text, tools):
    """一句话的全流程：② 注册表 -> ③ 人设(+召回) -> ⑤ 四拍 while -> ⑥ 提炼落盘。"""
    thread = get_or_create(state, thread_id)   # ② 会话注册表
    persona = PERSONAS[thread["expert"]]       # ③ 专家卡
    hits = recall(state, text)                 # 记忆召回：上轮提炼的事实这轮注入
    memory = ""
    if hits:
        lines = []
        for t in hits:
            lines.append(f"- {t}")
        memory = "[记忆库 · 关于这位用户的已知事实]\n" + "\n".join(lines)
    system = persona["persona"]
    if memory:
        system += "\n\n" + memory
    schemas = []
    for n in persona["tools"]:
        schemas.append(SCHEMAS_BY_NAME[n])
    thread["messages"].append({"role": "user", "content": text})
    messages = [{"role": "system", "content": system}] + thread["messages"]


    reply = "(已达最大步数，强制停止)"
    for _ in range(4):                         # ⑤ 第 2 章的四拍 while（护栏：最多四拍）
        msg = chat(messages, tools=schemas or None)  # 拍 1：问模型下一步干什么
        messages.append(msg)                   # 助手消息原样进历史
        if not msg.get("tool_calls"):          # 拍 4：没有工具调用 -> 最终回答
            reply = msg.get("content") or ""
            break
        for call in msg["tool_calls"]:         # 拍 2-3：执行工具，结果原样塞回上下文
            name = call["function"]["name"]
            args = json.loads(call["function"]["arguments"] or "{}")
            print(f"  [工具] {name}({args})")
            result = tools[name](**args)
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result, ensure_ascii=False)})

    thread["messages"].append({"role": "assistant", "content": reply})
    save_state(state)                          # 历史落盘
    extract_candidates(state, text, reply)     # ⑥ 提炼落盘
    return reply


# ------- 第 6 块：提醒线程 —— 不走主链的旁路（第 12 章调度器的旁路特化） -------
def run_scheduler(jobs):
    """后台线程：每秒扫提醒表；text 类提醒原样送出，不必打扰模型（第 12 章）。"""
    while True:
        due = []
        for job in jobs:
            if job["fire_at"] <= time.time():
                due.append(job)
        for job in due:
            jobs.remove(job)
            print(f"\n[提醒] 到点了：{job['text']}\n你：", end="", flush=True)
        time.sleep(1.0)


# ------- 入口：REPL（缺 OPENAI_BASE_URL 直接退出） -------
if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit("请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
                 "本地 Ollama 为 http://localhost:11434/v1）。")

    STATE.update(load_state())
    current = "thr_1"
    first = PERSONAS[get_or_create(STATE, current)["expert"]]
    jobs = []  # 提醒表；教学版不落盘，真实 Octop 的任务表在数据库里
    threading.Thread(target=run_scheduler, args=(jobs,), daemon=True).start()

    print(f"（{os.environ['OPENAI_BASE_URL']}，落盘：{STORE_PATH}）")
    print(f"\nMini-Octop 已就绪。当前会话 {current} · 专家 {first['name']}\n"
          f"{first['greeting']}\n输入 /help 看命令。\n")


    while True:
        try:
            text = input("你：").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not text:
            continue
        if text == "/quit":
            break
        if text == "/help":
            print("/new 新会话 · /switch 编号 换会话 · /expert 名字 换专家 · "
                  "/remind 秒 事 定提醒 · /quit 退出")
        elif text == "/new":  # 退房换新（第 3 章）：老房原样保留
            current = f"thr_{len(STATE['threads']) + 1}"
            p = PERSONAS[get_or_create(STATE, current)["expert"]]
            print(f"已开新会话 {current}（老会话原样保留）。{p['greeting']}")


        elif text.startswith("/switch ") and text.split(maxsplit=1)[1] in STATE["threads"]:
            current = text.split(maxsplit=1)[1]
            print(f"已切到 {current}。{PERSONAS[STATE['threads'][current]['expert']]['greeting']}")
        elif text.startswith("/expert ") and text.split(maxsplit=1)[1] in PERSONAS:
            get_or_create(STATE, current)["expert"] = text.split(maxsplit=1)[1]
            print(PERSONAS[text.split(maxsplit=1)[1]]["greeting"])
        elif text.startswith("/remind "):
            parts = text.split(maxsplit=2)
            if len(parts) == 3 and parts[1].isdigit():
                jobs.append({"fire_at": time.time() + int(parts[1]), "text": parts[2]})
                print(f"已注册提醒：{parts[1]} 秒后提醒你「{parts[2]}」。")
            else:
                print("用法：/remind 秒 事")
        elif text.startswith("/"):
            print("没这个命令、专家或房间。可用：/new /switch 编号 /expert 名字 /remind 秒 事。")
        else:
            print(agent_turn(STATE, current, text, TOOLS))
    print("再见！下次见。")
