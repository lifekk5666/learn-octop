"""ch12 —— 最小调度器：一张任务表 + 每秒扫描，到点让模型主动开口。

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

DEADLINE_SECONDS = 15  # 演示总时长：扫描循环跑满这么久后总控退出


def _field_ok(field, value):
    """cron 单个字段：只支持 *（等价 */1）和 */N 两种写法。"""
    if field == "*":
        return True
    if field.startswith("*/"):
        step = int(field[2:])
        if step <= 0:
            raise ValueError("*/N 的 N 必须是正整数")
        return value % step == 0
    raise ValueError(f"简化版 cron 只支持 * 或 */N，收到字段 {field!r}")


def cron_matches(expr, local):
    """五段 cron（分 时 日 月 周）的简化版匹配：五个字段逐个对照当前时刻。"""
    fields = expr.split()
    if len(fields) != 5:
        raise ValueError(f"cron 表达式需要 5 段，收到 {len(fields)} 段")
    actual = (local.tm_min, local.tm_hour, local.tm_mday,
              local.tm_mon, local.tm_wday + 1)  # 周一=1 … 周日=7
    for field, value in zip(fields, actual):
        if not _field_ok(field, value):
            return False
    return True


def register(jobs, name, trigger, prompt):
    """注册一个任务。trigger 只认 interval / date / cron 三种前缀。"""
    kind, _, value = trigger.partition(":")
    if kind not in ("interval", "date", "cron") or not value:
        raise ValueError(f"不认识的触发器：{trigger!r}")
    job = {"name": name,
           "trigger": trigger,
           "prompt": prompt,
           "enabled": True,        # date 任务跑完会被置为 False
           "runs": 0,
           "last_status": "待命",
           "last_slot": "",        # cron 防重：同一分钟只响一次
           "next_fire_at": 0.0}    # interval / date 的下次到期时刻
    if kind == "interval":
        job["next_fire_at"] = time.time() + int(value)
    elif kind == "date":
        # 一次性任务。教学版只认「年-月-日 时:分:秒」；Octop 用完整 ISO8601
        job["next_fire_at"] = time.mktime(time.strptime(value, "%Y-%m-%d %H:%M:%S"))
    else:
        # cron 从下一个匹配的分钟开始：注册瞬间不响，避免「挂上就跑」
        job["last_slot"] = time.strftime("%Y%m%d%H%M")
    jobs.append(job)


def chat(messages):
    """OpenAI 兼容 /chat/completions：主动消息永远只是一句话，不需要工具。"""
    body = json.dumps({"model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
                       "messages": messages}).encode()
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"].get("content") or ""


def fire(job):
    """到点了：组装消息 -> 发给真实 LLM -> 打印「主动消息」。"""
    stamp = time.strftime("%H:%M:%S")
    print(f"\n[{stamp}] 闹钟响：{job['name']}（{job['trigger']}）")
    # 组装消息：把「当下几点」也递给模型，主动开口才有时感
    prompt = f"现在是 {stamp}。{job['prompt']}"
    reply = chat([{"role": "user", "content": prompt}])
    print(f"主动消息：{reply}")
    job["runs"] += 1
    job["last_status"] = "ok"
    # 注：Octop 还分 task_type——text 类把提示词原样送出（提醒不必动模型），
    # agent 类才像这里一样把指令发进 LLM，让专家跑一轮再送出结果。


def run_scheduler(jobs, deadline):
    """每秒醒一次，扫一遍任务表：谁到期，谁响。"""
    while time.time() < deadline:
        now = time.time()
        local = time.localtime(now)
        for job in jobs:
            if not job["enabled"]:  # 已停用（如跑完的一次性任务）：跳过
                continue
            kind, _, value = job["trigger"].partition(":")
            if kind == "cron":
                slot = time.strftime("%Y%m%d%H%M", local)
                due = cron_matches(value, local) and slot != job["last_slot"]
            else:
                due = now >= job["next_fire_at"]
            if not due:
                continue
            fire(job)
            if kind == "cron":
                # 记下这一分钟的槽位：cron 精确到分，同一分钟绝不重复响
                job["last_slot"] = slot
            elif kind == "interval":
                job["next_fire_at"] = now + int(value)  # 算出下一拍，接着排队
            else:
                # date 一次性：跑完自动停用（无论成败），不再进入下一拍
                job["enabled"] = False
                job["last_status"] = "ok（一次性，已停用）"
                print(f"[{time.strftime('%H:%M:%S')}] {job['name']} 是一次性任务，已自动停用")
        time.sleep(1.0)  # 调度器的心跳；Octop 里这一拍由调度库接管


if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )

    start = time.time()
    jobs = []
    # 任务一：每 3 秒一次的循环问候（interval，会一直接着排队）
    register(jobs, name="贴身问候", trigger="interval:3",
             prompt="你是一位主动开口的贴身助理。直接说一句不超过 25 字的关心或提醒，"
                    "不要任何解释或引号。")
    # 任务二：8 秒后响一次的一次性鼓励（date，跑完自动停用）
    register(jobs, name="一次性鼓励",
             trigger=f"date:{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(start + 8))}",
             prompt="你是一位主动开口的贴身助理。直接说一句不超过 25 字的鼓励，"
                    "不要任何解释或引号。")
    # 想试 cron：把任务一的 trigger 换成 "cron:*/1 * * * *"，下一个整分时刻会响一次。


    print("已注册 2 个任务：")
    for job in jobs:
        print(f"  - {job['name']}: {job['trigger']}")
    print(f"调度器开始扫描（{DEADLINE_SECONDS} 秒后总控退出）……")

    run_scheduler(jobs, deadline=start + DEADLINE_SECONDS)

    print("\n[结算] 任务表最后状态：")
    for job in jobs:
        state = "已停用" if not job["enabled"] else "仍在值班"
        print(f"  - {job['name']}: 跑了 {job['runs']} 次，状态 {job['last_status']}，{state}")
