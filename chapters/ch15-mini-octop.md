# 第 15 章 · 动手组装 Mini-Octop

> **本章 motto：16 章的零件，拼成一台会干活的机器。**

![第 15 章主图：Mini-Octop 总装图——六个焊点、记忆闭环与提醒旁路](../assets/ch15-mini-octop.svg)

> **本章要解决的问题**：零件箱已经塞满——循环、会话、专家、记忆、提醒，每样都单独拆开看过，可零件不会自己变成机器。
> 读完本章你会亲手把它们焊成一只约 300 行的命令行小机器：多会话、换专家、调工具、有记性、到点自己开口——并且看清每个焊点在真实 Octop 里长成了什么。

---

## 15.1 场景引入：刚出师的装修工头

想象一位刚出师的装修工头。他没什么魔法，手里只有五样不起眼的东西：**一本工单登记簿**——三室两厅的活不会混在一张纸上，每个房间一页，干到哪儿记到哪儿，业主回头翻旧账，他翻到那一页就能接上话；**一沓师傅卡**——同样是「干活」，翻到水电卡就按水电的规矩说话办事，翻到油漆卡就只谈色号和光泽，卡上还写着这位师傅随身带哪些家伙；**一辆工具车**——电钻、卷尺、水平仪，嘴上说不准的事，动手量；**一个记事本**——每天收工后花一分钟写下「业主不喜欢亮面砖」，第二天开工前先翻一遍，免得踩同一颗雷；**一部带闹钟的手机**——业主说「明天九点提醒我验收」，他设个闹钟，到点自己开口，不用业主催。

注意两件事：工头之所以「像个人」，不是因为脑子特别聪明，而是这五样东西各司其职，他只是按规矩把它们串了起来——接活登记 → 挑卡开工 → 需要就取工具 → 收工记一笔 → 闹钟响了主动说；串起来的那条主链，就是第 2 章的四拍循环——问一句 → 看要不要动手 → 把结果递回去 → 直到交出答案，其余四样东西都是挂在这条主链上的零件。

前十四章里，这些零件我们已经一件一件拆开看过。本章只做一件事：把它们焊在同一台机器上。

## 15.2 概念详解：一台机器，六个焊点

Mini-Octop 的全部骨架约 300 行 Python，纯标准库。它的样子一张图就能画完——就是章首那张总装图。

读图：一条主链从上到下（① 输入 → ② 注册表 → ③ 专家卡 → ④⑤ 工具与四拍循环 → ⑥ 提炼落盘），外加两个回环——记忆闭环（⑥ 的产出在下一轮拼进 ③ 的 system prompt）和提醒旁路（输入侧 `/remind` 注册，后台线程到点开口，完全不经过主链）。

**焊点一：人设与记忆叠在同一个 system prompt 里。**每个回合开工前，先拿这句话去记忆库召回（教学版用 2-gram 重合度；真实 Octop 默认查全文索引 FTS5，向量是可选增强，命中后再按 BM25、重要度、置信度、新近度、来源层级五个因子重排），命中的事实拼成一段 `[记忆库 · 关于这位用户的已知事实]`，直接接在人设后面。模型看到的只有一份 system prompt——它并不知道自己「人设」和「记忆」是两套机制。

**焊点二：所有专家共用一张工具表，专家卡只挑自己的那几件。**`SCHEMAS_BY_NAME` 是货架，`persona["tools"]` 是购物清单——每轮只把清单上的 schema 发给模型。阿飞的清单是空列表，他就真的一件工具都摸不到，只能靠嘴皮子。「会不会动手」是专家卡的一部分，不是全局开关。

**焊点三：账本只记「说得出口的话」——这是教学版的取舍。**四拍循环里工具调来调去，工具结果只进本轮的 `messages`（这一轮模型看得见），不进落盘的 `thread["messages"]`；账本只留用户输入和最终回答。好处是落盘文件小、翻看容易；代价是下一轮模型看不到上一轮工具的原始返回。真实 Octop 存的是整份会话状态（连工具消息一起），所以它能把上一轮的工具结果也带进上下文。

**焊点四：提炼失败绝不拖垮主流程。**回合结束后，`extract_candidates` 让 LLM 从这段流水账里挑「值得长期记住的稳定事实」，去重后入库落盘；整个提炼包在 try 里，失败就静默跳过。聊天是主业务，记性是加分项——加分项坏了不能扣主业务的分。

**焊点五：两条线程，同一个终端。**主线程跑 REPL 和四拍循环；一条 daemon 线程每秒扫提醒表，到点直接把提醒打印出来。提醒只有一句话，是 `text` 类——原样送出，不必打扰模型（第 12 章）。

### Octop 的工程化形态

Mini-Octop 每个焊点，在真实 Octop 里都有一副更结实的骨架，位置一一对应：

| Mini-Octop 零件 | Octop 的工程化形态 |
|---|---|
| 单个 JSON 文件全量覆盖落盘 | 会话按 thread 增量持久化，崩溃不丢历史 |
| `PERSONAS` 字典 | 专家 manifest（`manifest.json`）+ 工作区 `AGENTS.md`：名字、描述、欢迎语、提示词文件清单；人设正文在 `AGENTS.md`，工具与模型参数在 agent 配置里，改完后台重载 |
| 静态的 `SCHEMAS_BY_NAME` 货架 | 工具注册表：内置 / HTTP / MCP 工具动态挂载，按 agent 配置挑出这一轮要用的那几件 |
| 2-gram 重合度召回 + 回合后提炼 | FTS 全文索引召回（向量可选）→ BM25 / 重要度 / 置信度 / 新近度 / 来源层级五因子重排；提炼在会话结束时后台跑，带重要度与置信度打分 |
| `jobs` 列表 + daemon 线程 | CronManager 调度器 + 数据库任务表：interval / date / cron、抢锁、宽限、记账（第 12 章） |
| `print` 到终端 | 通道层：网页（控制台）/ QQ / 微信走同一条出口（第 10 章） |

对照着看，你会发现 Octop 没有超出这张图——它只是把每个焊点从「教学版勉强能用」换成了「多用户在线上跑得稳」。看懂这 275 行，再看源码就不是迷路，而是对号入座。

## 15.3 可运行示例：300 行的总装

完整文件约 300 行，纯标准库、无第三方依赖（文件头的 import、UTF-8 护栏与 `STORE_PATH` 在正文中省略，自己拼文件时补上即可）。它把前几章的零件装成一只可交互的命令行小机器。本节把它拆成七步——每步先说清「这一步在干什么」，再贴对应的代码；文末附一次典型运行。

### 第 1 步 · 专家卡 + 会话注册表（第 3、4 章的两块积木）

`PERSONAS` 是师傅卡匣：每张卡四要素——名字、人设、随身工具清单、开场白。会话注册表就是工单登记簿：`get_or_create` 查到复用、查不到开新房，历史和状态全量落进一个 JSON 文件：

```python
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
```

`state` 是整台机器的账本：threads 记会话、notes 记便签、memory 记长期事实。第 3 章的会话隔离、第 4 章的专家卡，落成代码就这几十行。

### 第 2 步 · 工具表：天气 / 便签 / 记忆检索（第 2 章：Agent 的「手」）

schema 逐个写清楚，货架供专家卡按名取用。先看货架上的四件工具和它们的说明书：

```python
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
```

再把「手」接上：要读写账本的三个工具直接写成模块函数，读写模块级的 `STATE` 账本——不用闭包，工具函数只看自己的参数就行；`TOOLS` 是循环查找的「名字 -> 函数」表，`SCHEMAS_BY_NAME` 是说明书货架。

```python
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
```

注意 `search_memory` 这件「工具」——模型按 schema 点单，底层调的就是第 3 步的记忆召回。工具是什么不重要，说明书说清了就行。

### 第 3 步 · 记忆：召回与提炼（第 9 章的同款零件）

记忆召回先打分。中文没有空格分词，照搬第 9 章的朴素办法：两字滑窗当「词」，数 query 和记忆重合了几个片段：

```python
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
```

命中的才进 `scored`，重合多的排前面——这就是「命中优先」。第 9 章的完整版还有重要度兜底和限量注入；总装版只留最核心的一列 `assertion`，零件名字与第 9 章一一对应。

提炼在回合结束后跑：让 LLM 从流水账里挑「稳定事实」，去重入库落盘；整个包在 try 里，失败静默跳过——聊天是主业务，记性是加分项：

```python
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
```

`extract_candidates` 是第 9 章「提炼 + 转正」两拍的合体：`EXTRACT_PROMPT` 带 JSON 示例（含花括号），所以填流水账用 `replace` 而不是 `format`；`_strip_fences` 兜住模型爱包代码围栏的毛病；去重靠一个 `known` 集合——同一句事实绝不记两遍。

### 第 4 步 · chat：OpenAI 兼容入口（第 2 章同款）

照例没有新东西：与前几章同一个模型入口——发什么历史，回什么助手消息，原样交还，不包装、不转格式：

```python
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
```

### 第 5 步 · agent_turn：一轮全流程

这一个函数就是总装图上的主链。前半段做准备：注册表领房、专家卡定调、召回叠记忆、按卡挑工具：

```python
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
```

焊点一在这里落地：`system` 是「人设 + 记忆块」拼成的一份 prompt——模型不知道这是两套机制。后半段是第 2 章的四拍循环加收尾：

```python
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
```

注意焊点三——落进 `thread["messages"]` 的只有用户输入和最终回答，中间的工具交换只活在局部 `messages` 里。收尾三连：回答进历史、历史落盘、提炼入库。

### 第 6 步 · 提醒线程：不走主链的旁路

daemon 线程每秒扫一遍提醒表，到点直接打印。提醒只有一句话，是 `text` 类——原样送出，不必打扰模型（第 12 章）：

```python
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
```

名字与第 12 章的 `run_scheduler` 对齐：那边带总控 deadline，这边换成常驻 daemon 版——签名少一个参数，循环骨架一模一样。`end=""` 把「你：」提示符补回行尾，提醒插话不打断你的输入。

### 第 7 步 · 入口：REPL

`input()` 一行一行收命令。先启动：验环境、领房、起提醒线程、打招呼：

```python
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
```

`daemon=True` 是关键：主线程退出时这条线程自动收摊，不需要手动 join。然后是命令循环的前半——退出、帮助、开新房：

```python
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
```

后半是换会话、换专家、设提醒，以及把不是命令的话交给 `agent_turn`：

```python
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
```

`/remind` 只做一件事：往 `jobs` 表里添一行——注册动作发生在对话里，这正是第 12 章说的「自动化长在 Agent 的手上」。

以上十二块按正文顺序放进一个文件（文件头补上 import、UTF-8 护栏与 `STORE_PATH` 落盘路径）、保存为 `ch15_mini_octop.py`（运行时会在旁边生成落盘文件 `ch15_mini_octop_store.json`）。配好 `OPENAI_BASE_URL`（OpenAI 兼容接口地址，本地 Ollama 为 `http://localhost:11434/v1`）、`OPENAI_API_KEY`（可随便填）、`OCTOP_LEARN_MODEL`（模型名）三个环境变量，再执行 `python ch15_mini_octop.py` 即可运行。

### 一次典型的运行

一次典型的 REPL 会话（工具调用与记忆条数取决于接口和模型）：

```text
（http://localhost:11434/v1，落盘：…/ch15_mini_octop_store.json）

Mini-Octop 已就绪。当前会话 thr_1 · 专家 小八
你好，我是小八。吩咐的事我来办，要紧的事我替你记着。
输入 /help 看命令。

你：我下周去清迈旅行，不吃辣，对花生过敏
  [工具] add_note({'text': '用户对花生过敏，订餐需避开'})
（记忆管家：本轮记下 2 条 —— 用户下周去清迈旅行 / 用户对花生过敏）
记下了：不吃辣、对花生过敏，行程和餐饮我都会替您留心。

你：/new
已开新会话 thr_2（老会话原样保留）。你好，我是小八。吩咐的事我来办，要紧的事我替你记着。
你：帮我在清迈找家避开花生的馆子，顺便看看那边天气
  [工具] search_memory({'query': '清迈 花生 过敏'})
  [工具] get_weather({'city': '清迈'})
  [工具] add_note({'text': '清迈订餐避开花生'})
清迈今天晴，约 18°C，微风。根据记忆您对花生过敏，我已记下订餐避开花生，给您挑馆子时会避开泰式花生酱类菜品。

你：/remind 10 看一眼汤里有没有花生
已注册提醒：10 秒后提醒你「看一眼汤里有没有花生」。
[提醒] 到点了：看一眼汤里有没有花生
你：
```

注意三处细节：换到新会话 `thr_2` 后，模型依然知道「花生过敏」——上一轮提炼的事实这轮注入了；`/remind` 的提醒由后台线程抢在您说话前打印，还顺手把「你：」提示符补了回来；`search_memory` 这件「工具」，底层调的就是记忆召回。

把这次运行画成图——建议先看图，再回头读代码：

![第 15 章典型运行：多会话 · 记忆闭环 · 提醒旁路](../assets/ch15-typical-run.svg)

试试改两处：给阿飞的 `tools` 塞进一件 `get_weather`，看他会不会拧巴着用——「工具是不是我的」确实是卡的一部分；或把护栏 `range(4)` 改成 `range(2)`，观察工具连环调用被掐断时那句「已达最大步数」的兜底回答。

## 15.4 本章小结

- Mini-Octop = 六个焊点：REPL 输入、会话注册表、专家卡、工具表、四拍 loop、记忆提炼落盘，外加一条后台提醒线程。
- 专家卡四要素（名字 / 人设 / 工具 / 开场白）决定「谁在说话」；工具清单是卡的一部分，每轮按卡下发 schema。
- 记忆是闭环：回合后提炼、去重、落盘，下一轮召回注入 system prompt；提炼失败静默跳过，不拖垮主流程。
- 提醒是旁路：后台线程每秒扫描，`text` 类原样送出，不打扰模型；`/remind` 让注册提醒也长在对话里。
- 零件都是前几章的老面孔——组装的意义在接线：人设叠记忆、专家挑工具、两条线程共享一个终端。看懂这 300 行，真实 Octop 的源码就是这张图的放大版。

---

> **上一章**：[第 14 章 · 多用户与安全](ch14-multiuser-and-security.md)
> **下一章**：[第 16 章 · 进阶指引](ch16-advanced-guide.md)
