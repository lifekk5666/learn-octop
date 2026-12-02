"""ch06 —— 子智能体与委派：把子任务交给一间空屋子，主屋保持整洁。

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

REFINE_PROMPT = "继续打磨上一轮产出：更具体、更精炼，直接输出最终版，不要解释过程。"


SUBAGENT_ROLES = {
    "调研员": "你是调研员。只做调研：输出简明要点清单，每条一句话。不写文案，不寒暄。",
    "文案手": "你是文案手。只写文案：把给到的要点扩写成一段不超过 120 字的中文文案，直接给成品。",
}

# 主 agent 的岗位说明书：只调度，不动手
MAIN_SYSTEM = ("你是主 agent（项目经理）。你自己不调研、不写文案，"
               "只负责拆解任务、委派子智能体、汇总结论。")

DEFAULT_PLAN = {  # 模型拆解输出解析失败时的兜底方案
    "research": "调研「周末骑行」的吸引力：列出健康、装备、路线安全等要点，每条一句话。",
    "copy": "根据调研要点，为「周末骑行」写一段不超过 120 字的公众号文案。",
}


def chat(messages: list[dict]) -> dict:
    """与第 2 章同一个模型入口，本章不需要工具：发什么历史，回什么助手消息。"""
    body = json.dumps({"model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
                       "messages": messages}).encode("utf-8")
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]


def show(tag, messages) -> None:
    """上下文账本：条数 + 总字数。隔离与否，数字最诚实。"""
    chars = 0
    for m in messages:
        chars += len(str(m.get("content") or ""))
    print(f"  [{tag}] 上下文 {len(messages)} 条 / {chars} 字")


def run_sub_agent(name, task, rounds=2) -> str:
    """空屋子：全新 messages[]，与主 agent 的上下文零共享。"""
    messages = [
        {"role": "system", "content": SUBAGENT_ROLES[name]},  # 自己的岗位说明书
        {"role": "user", "content": task},                    # 主屋递进来的纸条
    ]
    answer = ""
    for round_no in range(1, rounds + 1):
        answer = chat(messages).get("content") or ""  # 自己的循环，自己的记忆
        messages.append({"role": "assistant", "content": answer})
        show(f"子·{name} 第{round_no}步", messages)
        if round_no < rounds:
            messages.append({"role": "user", "content": REFINE_PROMPT})
    return answer  # 只把结论搬回主屋；全程上下文留在这间屋里


def task(description, subagent_type) -> str:
    """空屋子的门：与真实 harness 同名同形——说明书 + 岗位名进，一行结论出。"""
    print(f"[task] 把任务说明书递给 {subagent_type}（{len(description)} 字，不带主上下文）")
    answer = run_sub_agent(subagent_type, description)
    print(f"[task] {subagent_type} 只回传结论 {len(answer)} 字；空屋子随即清空")
    return f"{subagent_type}: {answer}"  # 主上下文里只多这一行


def decompose(goal) -> dict:
    """拍 1：拆解。让模型把总任务拆成两个子任务（JSON）；解析失败就用兜底方案。"""
    messages = [
        {"role": "system", "content": MAIN_SYSTEM},
        {"role": "user", "content": f"总任务：{goal}\n"
         "把它拆成两个子任务，只输出 JSON："
         '{"research": "调研子任务的描述", "copy": "写作子任务的描述"}'},
    ]
    raw = chat(messages).get("content") or ""
    show("主 agent 拆解后", messages)

    plan = {}
    match = re.search(r"\{.*\}", raw, re.S)
    if match:
        try:
            plan = json.loads(match.group(0))
        except ValueError:
            plan = {}
    for key, fallback in DEFAULT_PLAN.items():
        if not isinstance(plan.get(key), str) or not plan[key].strip():
            plan[key] = fallback
    print("[主 agent] 拆解完成：调研要点 + 扩写文案")
    return plan


def main():
    goal = "为「周末骑行」写一段公众号文案"
    print(f"用户：{goal}\n（{os.environ['OPENAI_BASE_URL']}）\n")

    plan = decompose(goal)  # 拍 1：拆解

    # 拍 2：委派两间空屋子。递给文案手的纸条里，捎上调研员的结论。
    print()
    research_reply = task(plan["research"], "调研员")
    print()
    note = f"{plan['copy']}\n\n可直接采用的调研要点：\n{research_reply.split(': ', 1)[-1]}"
    copy_reply = task(note, "文案手")

    # 拍 3：汇总——主上下文里只有两行结论，没有过程
    print()
    final_messages = [
        {"role": "system", "content": MAIN_SYSTEM},
        {"role": "user", "content": f"总任务：{goal}"},
        {"role": "user", "content": f"调研员结论：{research_reply.split(': ', 1)[-1]}"},
        {"role": "user", "content": f"文案手结论：{copy_reply.split(': ', 1)[-1]}"},
        {"role": "user", "content": "把文案手结论整理为最终答案，直接输出文案。"},
    ]
    show("主 agent 汇总", final_messages)
    final = chat(final_messages).get("content") or ""
    print(f"\n主 agent：{final}")
    print("\n（主 agent 只发起 2 次 LLM 调用——拆解与汇总；"
          "两位子 agent 的中间过程全部留在各自的空屋里。）")


if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )
    main()
