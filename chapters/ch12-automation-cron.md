# 第 12 章 · 自动化：定时任务与主动关怀

> **本章 motto：最好的助理，会在正确的时间自己开口。**

![第 12 章主图：任务表交给调度器，到点让模型主动开口](../assets/ch12-automation-cron.svg)

> **本章要解决的问题**：助理再聪明，也只有你先说话，它才动一下。
> 读完本章你会明白：**让助理「自己开口」的，不是更聪明的模型，而是一张任务表和一个每秒扫描的循环。**
> 到点送提醒的定时任务，与挑时机问冷暖的主动关怀，都长在这同一个骨架上。

---

## 12.1 场景引入：不用你开口的管家

想象你雇了一位极其称职的管家。他从不站在你面前等指令，但你从没漏过一件大事：周日晚饭时你随口一句「周五要交季度报告，怕忘」，当晚他就在日历上圈了一个格子；周五早上八点铃响，你没有催他，他自己拎着一张便签走到门口——「今天是交报告的日子」；周六下午，他翻了翻这几天的记事：项目黄了、你情绪低落、已经三天没怎么说话——他挑了这一件，轻轻问了一句：「上周聊到的那件事，后来还好吗？」

注意两件事：管家的「主动」不是魔法——到点就响的那一半，靠的是闹钟和日历；挑时机、挑话题的那一半，靠的是翻记事本。什么时候说，和说什么同样重要：深夜不打扰，你正和他说话时不插嘴，刚聊过的事不重复。

智能体助理面对同样的问题：第 2 章的那个 while 循环，只在「用户来了」的时候转——你不发消息，它永远沉默。本章给循环装上两只发条。在 AI 工程里，这对分工可以一句话说清：**定时任务认钟表，主动关怀认时机；两者共享同一副骨架——触发器、提示词、投递目标。**

![第 12 章两只发条：定时任务认钟表，主动关怀认时机](../assets/ch12-two-clocks.svg)

## 12.2 概念详解：到点就响的钟，挑时机开口的心

整个自动化系统只有一张任务表，每个任务由三样东西定义：**什么时候**（触发器）、**说什么**（提示词）、**送到哪**（投递目标）。

**触发器：四种「什么时候」。**

| 触发器 | 写法 | 语义 |
|---|---|---|
| `interval` | `interval:3600` | 每隔 N 秒一次，跑完接着排下一拍 |
| `date` | `date:2026-01-01T09:00:00` | 一次性：到点跑一次，无论成败跑完自动停用 |
| `cron` | `cron:0 9 * * *` | 五段表达式（分 时 日 月 周），认日历的循环任务 |
| 事件触发 | `agently:<连接器>` | 不是钟表：收到新邮件才触发（连接器见第 11 章） |

**任务类型：两种「说什么」。**

- **`text` 提醒类**：提示词就是消息本身，到点**原样送出**，不打扰模型——「该喝水了」不需要动用大脑。
- **`agent` 任务类**：提示词是**给专家的指令**，每次都送进 LLM 让专家跑一轮，适合要查新数据的活——「把今早邮箱里的邮件摘要一下」。

**主流程四步，一个循环：**

![第 12 章主流程四步：注册 → 扫描 → 组装 → 送出，出口是下一拍](../assets/ch12-pipeline.svg)

读图：这个循环的出口不是「任务完成」，而是下一拍——`interval` 算出下一个到期点继续排队，`date` 跑完自动退出。调度器永远只回答一个问题：**现在谁到期了？**

**投递目标：消息送到哪。**投递目标记的是一个**通道会话**：默认跟着该通道**最近一次对话**走；也可以用 `thread:` 钉死在某一段历史会话里；或者每次 `fresh_thread` 开一张新白纸。送出的动作与用户消息走同一条出口——面板、QQ、微信，一视同仁。

**三道工程护栏**（没有它们，多实例一上线就乱）：

- **抢锁**：多个实例盯着同一张任务表，跑之前先认领——谁抢到锁谁跑，同一拍绝不会被送两次。
- **宽限**：错过怎么办？周期任务宽限 60 秒，下一次扫描补上一拍；一次性任务没有「下一拍」，宽限长达一天，再不跑就标记「已错过」并停用。
- **记账**：每次运行都记下时间、状态、报错——任务表本身就是运行日志。

### Octop 把这套机制工程化成了两只发条

- **「每天八点给我一份天气摘要」也要打开设置页吗？**——**定时任务（cron）**：任务表持久化在数据库里，进程重启后由调度管理器（CronManager）对账重建，一个闹钟都不丢；投递服务（CronDeliveryService）拿着触发器、提示词、目标会话这三样东西，在会话锁内把消息送进通道。更妙的是，专家手里挂着 `cronjob_create` / `cronjob_update` 这几件工具——你在聊天里说一句，专家**当场调用工具把任务注册进表里**，不需要你打开任何设置页。注册定时任务，本身就是专家的一件「手」。
- **主动开口怎么才不像机器打卡？**——**主动关怀（proactive care）**刻意**不认钟表**：在最小和最大间隔之间**随机**抽一个时刻，到点后过三道闸门才允许开口：

![第 12 章主动关怀：随机挑时刻，三道闸门把住分寸](../assets/ch12-care-gates.svg)

素材不靠猜，靠**记忆打分**：把近几天的「生活事件」按 **强度 × 情绪权重 × 新近度** 打分——难过、愤怒这些负面情绪权重更高，同一个人只挑最重的一件，已经推送过的不再重复。挑好后让 LLM 生成一条不超过 200 字的短消息；发送前还有最后一道复核——**你刚好回来了，这条就悄悄丢弃。**定时任务追求「分毫不差」，主动关怀追求「恰如其分」：同为自动化，一个对钟表负责，一个对分寸负责。

## 12.3 可运行示例：给模型装上一只「会自己响的闹钟」

完整文件 162 行，纯标准库、无第三方依赖（文件头的 import、UTF-8 护栏与 `DEADLINE_SECONDS` 在正文中省略，自己拼文件时补上即可）。它给你的模型装上一只「会自己响的闹钟」：注册两个任务——每 3 秒响一次的循环问候、8 秒后响一次的一次性鼓励——调度器每秒扫一遍任务表，到点就让真实 LLM 主动说一句话。本节把它拆成六步——每步先说清「这一步在干什么」，再贴对应的代码；文末附一次典型运行。

### 第 1 步 · cron 简化版：五个字段逐个对照当前时刻

先看「什么时候」怎么匹配。Octop 用完整 Unix crontab 语义；教学版砍到只剩 `*` 与 `*/N`——匹配逻辑一眼能看完：

```python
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
```

`cron_matches` 把「分 时 日 月 周」五段逐个对照当前时刻——`zip(fields, actual)` 就是把手里的两串值一对一配成对；`_field_ok` 只认两种写法：`*` 表示每拍都行，`*/N` 表示每 N 拍一次。收到别的写法直接报错——教学版宁可严格，不许含糊。

### 第 2 步 · 任务表：register 把三要素记进一张表

再看任务表怎么长出来。`register` 只做一件事：把触发器、提示词、名字三要素记成一行 dict：

```python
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
```

三种触发器在注册时各有准备：`interval` 算出第一拍的到期时刻；`date` 解析成时间戳；`cron` 只记下当前分钟的槽位——注册瞬间不响。`partition(":")` 是按第一个冒号把字符串切成三段（前缀、冒号、值）。`enabled` / `runs` / `last_status` 这些状态字段，就是 12.2 说的「记账」雏形。

### 第 3 步 · 模型入口 chat()

照例没有新东西——但注意它比前几章更瘦：

```python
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
```

与第 2 章同源的模型入口，但更瘦：主动消息永远只是一句话，不追问、不调工具，所以不需要工具 schema。

### 第 4 步 · 响铃：fire 组装消息送给真实 LLM

到点之后做什么？`fire` 组装消息、发给模型、记账：

```python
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
```

把「当下几点」也递给模型——主动开口才有时感（深夜的问候不该像正午）。每响一次，`runs` 加一、状态记 ok——任务表本身就是运行日志。

### 第 5 步 · 调度循环：核心只有这一个 while

核心只有这一个 while：每秒醒一次，扫一遍任务表：

```python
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
```

循环里藏着三种触发器各自不同的命运：`cron` 同一分钟绝不重复响（槽位对账），`interval` 算出下一拍接着排队，`date` 跑完自禁。`time.sleep(1.0)` 是调度器的心跳——Octop 里这一拍由调度库（APScheduler）接管。

### 第 6 步 · 入口：注册两个任务，跑 15 秒

入口先注册两个任务：一个每 3 秒响一次的循环问候（`interval`），一个 8 秒后响一次的一次性鼓励（`date`）：

```python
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
```

想试 `cron`：把任务一的触发器换成 `"cron:*/1 * * * *"`，任务会在**下一个整分时刻**响一次，且同一分钟内绝不重复。

然后把任务表交给调度器，跑满 15 秒后收账：

```python
    print("已注册 2 个任务：")
    for job in jobs:
        print(f"  - {job['name']}: {job['trigger']}")
    print(f"调度器开始扫描（{DEADLINE_SECONDS} 秒后总控退出）……")

    run_scheduler(jobs, deadline=start + DEADLINE_SECONDS)

    print("\n[结算] 任务表最后状态：")
    for job in jobs:
        state = "已停用" if not job["enabled"] else "仍在值班"
        print(f"  - {job['name']}: 跑了 {job['runs']} 次，状态 {job['last_status']}，{state}")
```

[结算] 打印两种命运：贴身问候仍在值班，一次性鼓励已自动停用。

以上七块按正文顺序放进一个文件（文件头补上 import、UTF-8 护栏与 `DEADLINE_SECONDS`）、保存为 `ch12_cron.py`；配好 `OPENAI_BASE_URL`（OpenAI 兼容接口地址，本地 Ollama 为 `http://localhost:11434/v1`）、`OPENAI_API_KEY`（可随便填）、`OCTOP_LEARN_MODEL`（模型名）三个环境变量，再执行 `python ch12_cron.py` 即可运行（跑满 `DEADLINE_SECONDS` 秒后自动收账退出）。

（措辞取决于模型，条数取决于接口延迟；此处为示意）

```text
已注册 2 个任务：
  - 贴身问候: interval:3
  - 一次性鼓励: date:2026-11-26 10:00:08
调度器开始扫描（15 秒后总控退出）……

[10:00:03] 闹钟响：贴身问候（interval:3）
主动消息：早安！出门前看一眼今天的日程，先难后易。

[10:00:08] 闹钟响：一次性鼓励（date:2026-11-26 10:00:08）
主动消息：把最难的那步迈出去，今天就算赢了一半。
[10:00:08] 一次性鼓励 是一次性任务，已自动停用

[10:00:12] 闹钟响：贴身问候（interval:3）
主动消息：盯屏幕有一会儿了，起身接杯水，望望窗外最远的地方。

[结算] 任务表最后状态：
  - 贴身问候: 跑了 4 次，状态 ok，仍在值班
  - 一次性鼓励: 跑了 1 次，状态 ok（一次性，已停用），已停用
```

把这次运行画成图——建议先看图，再回头读代码：

![第 12 章典型运行：一张任务表，两种命运](../assets/ch12-typical-run.svg)

注意两种命运的分野：`interval` 的贴身问候跑完接着排队，`date` 的一次性鼓励跑完自禁。试试改两处：把 `interval:3` 换成 `interval:8`，观察两次响铃被拉开；或把触发器换成 `cron:*/1 * * * *`——任务会在**下一个整分时刻**响一次，且同一分钟内绝不重复。

## 12.4 本章小结

- 自动化三要素：**触发器**（什么时候）、**提示词**（说什么）、**投递目标**（送到哪），一张任务表全记下。
- 触发器四家：`interval` 每 N 秒、`date` 一次性跑完自禁、`cron` 五段表达式，以及「新邮件」这类外部事件——钟表之外还有事件。
- `text` 类原样送出不打扰模型，`agent` 类让专家跑一轮；投递可跟最新会话、钉住历史、或每次开新会话；跑前抢锁、错过有宽限、运行必记账。
- 主动关怀是另一只发条：随机挑时刻 + 三道闸门 + 记忆打分挑素材 + 发送前最后一道复核。
- 你在聊天里说「每天八点提醒我」，注册任务本身就是专家的一件工具——自动化长在 Agent 的手上，不在设置页里。

---

> **上一章**：[第 11 章 · 连接器 Connectors](ch11-connectors.md)
> **下一章**：[第 13 章 · ACP 协议](ch13-acp-protocol.md)
