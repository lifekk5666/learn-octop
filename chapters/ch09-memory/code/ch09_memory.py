"""ch09 —— 记忆：模型没记性，系统给它记性。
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

MEMORY_PATH = Path(__file__).with_name("ch09_memory_store.json")


# 每条记忆是一个 dict，键名照搬真实源码 octop_memory：
#   candidate_type: Fact / Decision / Task / Preference（源码第五个 ConflictCandidate 表示与旧记忆冲突）
#   importance: high / medium / low
#   assertion: 一句独立成立的事实（否定词必须原样保留——防稀释铁律）


def load_memory(path):
    """把上次保存的记忆读回来；第一次运行没有文件，就是空库。"""
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return []


def save_memory(path, memories):
    """记忆落盘——记忆的生命比单次对话长，这正是它与聊天记录的区别。"""
    path.write_text(json.dumps(memories, ensure_ascii=False, indent=2), encoding="utf-8")


def promote(cands, memories):
    """转正：候选进入正式记忆列表（真实源码由 pipeline/promotion 校验后转正）。"""
    return memories + cands


def overlap(query, text):
    """query 与 text 有多少个两字片段重合——中文没有空格，滑窗两字当「词」用。"""
    hits = 0
    for i in range(len(query) - 1):
        if query[i:i + 2] in text:
            hits += 1
    return hits


def recall(query, memories, limit=3):
    """召回：先挑命中的；命中不够，没命中的按重要度从高到低顶上来。"""
    hits = []
    for m in memories:
        if overlap(query, m["assertion"]) > 0:
            hits.append(m)
    if len(hits) < limit:  # 兜底：重要度从高到低补足名额
        for level in ("high", "medium", "low"):
            for m in memories:
                if m not in hits and m["importance"] == level:
                    hits.append(m)
    return hits[:limit]


EXTRACT_PROMPT = """你是记忆管家。从下面这段已结束的对话流水账里提炼「值得长期记住的稳定事实」
（偏好、决定、待办），忽略寒暄闲聊。每条输出三个字段：
- candidate_type：Fact / Decision / Task / Preference 之一
- importance：high / medium / low（涉及健康安全或强烈偏好评 high）
- assertion：一句独立成立的事实。必须保留否定词——「不做 X」绝不能提炼成「做 X」
只输出 JSON 数组，例如：
[{"candidate_type": "Preference", "importance": "high", "assertion": "用户对海鲜过敏"}]

对话流水账：
{dialogue}"""


def _strip_fences(text):
    """容忍模型把 JSON 包进代码围栏：只截取首个 [ 到最后一个 ]。"""
    start, end = text.find("["), text.rfind("]")
    if end <= start:  # 没找到 [ 或 ]：end 为 -1 时 end <= start 恒成立
        raise ValueError(f"模型没有返回 JSON 数组：{text[:120]!r}")
    return text[start:end + 1]


def extract_candidates(raw):
    """提炼：让 LLM 从流水账里挑出值得长期记住的事实，返回候选列表。"""
    reply = chat([{"role": "user", "content": EXTRACT_PROMPT.replace("{dialogue}", raw)}])
    items = json.loads(_strip_fences(reply))
    cands = []
    for it in items:
        if isinstance(it, dict) and it.get("assertion"):
            cands.append({
                "candidate_type": it.get("candidate_type", "Fact"),
                "importance": it.get("importance", "low"),
                "assertion": str(it["assertion"]).strip(),
            })
    return cands


def chat(messages):
    """与第 2 章同一个模型入口：发什么历史，回什么文本。"""
    body = json.dumps({"model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
                       "messages": messages}).encode("utf-8")
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())
    return data["choices"][0]["message"].get("content") or ""


def main():
    memories = load_memory(MEMORY_PATH)

    print("第 1 轮对话（新会话）")
    round1_user = "我对海鲜过敏，平时喜欢爬山，周末常去郊外徒步。"
    print(f"用户：{round1_user}")
    reply1 = chat([{"role": "user", "content": round1_user}])
    print(f"助手：{reply1}")

    # 对话结束：提炼 -> 转正 -> 落盘
    dialogue = f"用户：{round1_user}\n助手：{reply1}"
    cands = extract_candidates(dialogue)
    memories = promote(cands, memories)
    save_memory(MEMORY_PATH, memories)
    print()
    for c in cands:
        print(f"  [提炼 · {c['candidate_type']} · {c['importance']}] {c['assertion']}")


    print("\n第 2 轮对话（新会话，模型上下文为空）")
    question = "周末推荐个吃饭的地方？"
    hits = recall(question, memories)
    print(f"[召回] 注入 {len(hits)} 条记忆到 system prompt")
    for c in hits:
        print(f"  · {c['assertion']}")

    system_prompt = "你是用户的私人助理。"
    if hits:
        block = "[记忆库 · 关于这位用户的已知事实]\n"
        for c in hits:
            block += f"- {c['assertion']}\n"
        system_prompt += "\n" + block
    print(f"\n用户：{question}")
    reply2 = chat([{"role": "system", "content": system_prompt},
                   {"role": "user", "content": question}])
    print(f"助手：{reply2}")


if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )
    main()
