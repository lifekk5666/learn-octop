"""ch03 —— 会话与多用户：每个对话都是一间独立的房间。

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
    sys.stdout.reconfigure(encoding="utf-8")


BASE_DIR = "ch03_rooms"                                    # 酒店档案柜：登记簿和客房都放这里
REGISTRY_PATH = os.path.join(BASE_DIR, "registry.json")    # 登记簿：一行 = session_key → thread_id
ROOMS_DIR = os.path.join(BASE_DIR, "rooms")                # 客房：一间房一个 .jsonl 流水账文件

LOCK = threading.Lock()   # 前台的排队队伍：同一时刻只放一位客人进窗口办登记


def make_key(agent, channel, subject, chat="dm"):
    """四段拼出唯一键：哪个专家 + 哪条通道 + 哪个对象 + 哪种聊天。"""
    return f"{agent}:{channel}:{subject}:{chat}"


def new_thread_id():
    """房号由前台生成：thr_ 前缀 + 一段几乎不会重复的随机编号。"""
    return f"thr_{uuid.uuid4().hex[:8]}"


def room_path(thread_id):
    """一间房 = 一个流水账文件：rooms/<thread_id>.jsonl。"""
    return os.path.join(ROOMS_DIR, f"{thread_id}.jsonl")


def load_registry():
    """启动时把登记簿读回来；文件不存在就当一家空酒店。"""
    if os.path.exists(REGISTRY_PATH):
        with open(REGISTRY_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_registry(registry):
    """登记簿很小（每间客房只占一行），整份写回足够了。"""
    with open(REGISTRY_PATH, "w", encoding="utf-8") as f:
        json.dump(registry, f, ensure_ascii=False, indent=2)


def get_or_create(registry, session_key):
    """前台动作一：查到就复用，查不到就开新房、登记一行。"""
    if session_key in registry:                    # 第一眼：不用排队，先翻一眼簿子
        return registry[session_key]
    with LOCK:                                     # 排队进窗口：同一时刻只办一位
        if session_key in registry:                # 第二眼：排队时前面的人可能刚办好
            return registry[session_key]
        thread_id = new_thread_id()                # 开新房：房号由前台发，不由客人编
        open(room_path(thread_id), "w").close()    # 造一间空房（建一个空文件）
        registry[session_key] = thread_id          # 登记一行
        save_registry(registry)
        return thread_id


def reset(registry, session_key):
    """前台动作二：退房换新——同一行登记指向一间全新的空房。"""
    with LOCK:
        thread_id = new_thread_id()
        open(room_path(thread_id), "w").close()
        registry[session_key] = thread_id          # 只改这一行；旧房不拆，行李原样封存
        save_registry(registry)
        return thread_id


def append_turn(thread_id, user_text, reply):
    """流水账追加：两条消息各占一行，写在文件末尾，老内容一动不动。"""
    with open(room_path(thread_id), "a", encoding="utf-8") as f:
        f.write(json.dumps({"role": "user", "content": user_text}, ensure_ascii=False) + "\n")
        f.write(json.dumps({"role": "assistant", "content": reply}, ensure_ascii=False) + "\n")


def load_history(thread_id):
    """按行读回这间房的流水账——就是发模型时要用的 history。"""
    history = []
    if not os.path.exists(room_path(thread_id)):
        return history
    with open(room_path(thread_id), encoding="utf-8") as f:
        for line in f:
            history.append(json.loads(line))
    return history


def chat(messages):
    """与第 2 章同一个模型入口，只是不带工具：发什么历史，模型就只看见什么。"""
    body = json.dumps(
        {
            "model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
            "messages": messages,
        }
    ).encode("utf-8")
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


def chat_turn(registry, session_key, user_text):
    """一轮完整对话，固定五拍。连续感来自第 1、2 拍，隔离感也来自第 1、2 拍。"""
    thread_id = get_or_create(registry, session_key)           # 拍 1) 前台：拿房号
    history = load_history(thread_id)                          # 拍 2) 客房：行李搬回来
    history.append({"role": "user", "content": user_text})     # 拍 3) 新消息进房
    reply = chat(history)["content"]                           # 拍 4) 整房发给模型
    append_turn(thread_id, user_text, reply)                   # 拍 5) 两行流水当场落盘
    return reply


if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )

    os.makedirs(ROOMS_DIR, exist_ok=True)     # 档案柜还没建就先建好
    registry = load_registry()
    print(f"（{os.environ['OPENAI_BASE_URL']}，登记簿：{REGISTRY_PATH}）\n")

    key_a = make_key("expert-a", "dashboard", "u1")   # 专家 a · 控制台 · 用户 1 · 私聊
    key_b = make_key("expert-a", "dashboard", "u2")   # 专家 a · 控制台 · 用户 2 · 私聊

    # 剧本上半场：A、B 两位客人交错提问
    script = [
        (key_a, "我想去日本旅游，帮我推荐一个城市。"),
        (key_b, "我想学做红烧肉，讲讲关键步骤。"),
        (key_a, "我刚才说想去哪个国家旅游？"),   # A 应记得：日本
        (key_b, "我跟你提过旅游的事吗？"),       # B 应答：没有——A 房的历史看不见
    ]
    for session_key, text in script:
        print(f"── {session_key} " + "─" * 16)
        print(f"用户：{text}")
        print(f"模型：{chat_turn(registry, session_key, text)}\n")

    # 剧本下半场：B 点了「开个新对话」（reset），再问同一句
    print(f"── B 点了「开个新对话」：reset({key_b}) " + "─" * 8)
    new_room = reset(registry, key_b)
    print(f"   登记行改指新房 {new_room}，旧房行李原样封存\n")
    print(f"── {key_b} " + "─" * 16)
    print("用户：我们刚才聊了什么？")
    print(f"模型：{chat_turn(registry, key_b, '我们刚才聊了什么？')}\n")
    print("重跑脚本你会发现：A 房还记得日本，B 房只记得 reset 之后的事——")
    print("因为 B 的旧房文件还在，只是登记行不再指向它。")
