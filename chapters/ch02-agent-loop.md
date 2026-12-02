# 第 2 章 · Agent Loop：智能体的大脑

> **本章 motto：一个循环 + 一双手，就是全部的起点。**

![第 2 章主图：章鱼操作员面前的 Agent 循环](../assets/ch02-agent-loop-v2.svg)

> **本章要解决的问题**：LLM 只会「输出文字」，它既不能查天气、也不能写文件。
> 读完本章你会明白：**让模型开始「动手」的，不是模型本身，而是一个朴素到极致的 while 循环。**
> 这个循环是 Octop 里所有能力——专家、专家团、知识库、定时任务——共同的地基。

---

## 2.1 场景引入：会查天气的实习生

想象你雇了一位极其聪明但被蒙住双眼的实习生。他坐在小黑屋里，只能通过一张纸条和你交流：

1. 你把问题写在纸条上递进去：「北京今天适合跑步吗？」
2. 他写回复：「我需要先查天气。请帮我查北京今天的天气。」
3. 你出门查了天气，把结果写下来递进去。
4. 他看完，写出真正的回答：「晴，18°C，3 级风，非常适合跑步。」

注意两件事：

- **实习生自己出不了门**。他的一切「行动」都必须经过你——你查、你写、你递回去。
- **决定「要不要查、查什么」的是他，动手的是你。**

LLM 就是这位实习生。递纸条查天气的你，就是本章要写的那个循环——

![第 2 章纸条对话：你（循环）与实习生（LLM）的一次完整交接](../assets/ch02-note-passing.svg)

在 AI 工程里，这对关系有个精确的分工说法：**模型输出意图，代码执行意图。**

## 2.2 概念详解：循环的「四拍」

整个 agent loop 只有一个 while 循环，但它每圈有固定的四拍：

![Agent Loop 的四拍：抽象结构](../assets/ch02-four-beats.svg)

读图：唯一出口是第 4 拍——模型**自己**决定什么时候不再调用工具。循环代码从不替模型做「任务完成了没有」的判断。

**支撑这个循环的只有三个数据结构：**

| 结构 | 角色 | 类比 |
|---|---|---|
| `messages[]` | 循环的唯一记忆。每拍发生的事都追加进去 | 纸条对话的全部历史 |
| `TOOLS` 工具表 | 名字 → Python 函数的映射，Agent 的「手」 | 你能替实习生办的事 |
| 工具调用请求 | 模型输出的意图：`{"name": ..., "arguments": ...}` | 实习生纸条上的请求 |

**两道护栏**（没有它们，循环会烧钱且失控）：

- **最大步数** `max_steps`：防止模型无限循环调用工具。
- **停止条件**：只有「响应里没有 `tool_calls`」才算结束。不要用「模型说了句像结论的话」当停止条件——不可靠。

### Octop 把这个循环工程化成了两级

上面的迷你循环是原理。Octop 是多用户平台，同样的循环在生产环境里长成了两条路径：

![Octop 把这个循环工程化成了两条路径](../assets/ch02-two-paths.svg)

**路径一 · 原生专家**：循环跑在 Octop 自己的进程里，规划、上下文压缩、子智能体、记忆、权限审批这些中间件一层层叠在循环上——这正是后续各章的主题。

**路径二 · 托管专家（ACP）**：循环跑在**另一个进程**里（与 Octop 同机的本地子进程），两边靠 ACP（Agent Client Protocol）协议对话。问题来了：runner 进程看不到 Octop 内存里的工具怎么办？Octop 的答案是把每类能力包装成一个微型的 MCP 服务，**每回合开头**按需算一份清单、随 `session/new`（或 `session/load`）交给 runner——知识库搜索、专家委派、文件、定时任务、记忆、插件，最多六件「回环（loopback）工具」。

无论哪条路径，**拆开包装后都是本章这个 while 循环。**

## 2.3 可运行示例：把循环写出来

完整文件 107 行，纯标准库、无第三方依赖（文件头的 import 与 UTF-8 护栏在正文中省略，自己拼文件时补上即可）。本节先把四拍拆开看（第 1–5 步），再把它们拼成 `run_agent`，最后补上模型入口和工具配件；文末附一次典型运行。

### 第 1 步 · 用户问题成为第一条消息

Agent 的全部记忆就是一个消息列表 `messages`。循环开始前，它只有一条：

```python
messages = [{"role": "user", "content": user_question}]
```

### 第 2 步 · 问模型：下一步干什么？

把整份历史发给模型，拿回它的助手消息，**原样**追加进历史：

```python
msg = chat(messages)    # 把 messages 发给模型，返回助手消息
messages.append(msg)    # 助手消息原样进历史
```

`chat()` 是我们唯一的「模型入口」，实现放在后面。先记住它的约定：输入一份 `messages`，输出一条助手消息——要么带着 `tool_calls`（模型想动手），要么只带 `content`（模型想说话）。

### 第 3 步 · 模型没调工具？任务结束

```python
if not msg.get("tool_calls"):   # 模型不动手了 = 任务结束
    return msg.get("content") or ""
```

注意：「任务完成了没有」由**模型**判断——它不再要工具，循环就停。代码里 `msg.get("tool_calls")` 是字典取值的安全写法：键不存在时返回 `None`，不会报错。

### 第 4 步 · 执行每个工具，结果喂回

模型想动手时，查工具表逐个执行，结果以 `tool` 消息挂回历史，`tool_call_id` 标明它回答的是哪一次调用。`json.loads` 把模型给的 JSON 字符串变回字典；`tools[name](**args)` 里的 `**` 是把字典拆成一个个参数传进工具函数。

```python
for call in msg["tool_calls"]:
    name = call["function"]["name"]
    args = json.loads(call["function"]["arguments"] or "{}")
    result = tools[name](**args)   # 查工具表，执行
    print(f"[第{step}步] {name}({args}) -> {result}")
    messages.append(
        {
            "role": "tool",
            "tool_call_id": call["id"],
            "content": json.dumps(result, ensure_ascii=False),
        }
    )
```

### 第 5 步 · 回到第 2 步

结果已经在历史里，回到第 2 步再问模型——这就是「循环」两个字的本义。唯一的外挂是一个护栏：最多转 `MAX_STEPS` 圈，防止模型无限调用工具。

### 拼起来：核心函数 run_agent

五步连成一个函数，20 行出头，Agent 的「脑」就齐了——`for` + 步数上限把停止护栏也顺手装上了。`range(1, max_steps + 1)` 生成 1 到 `max_steps` 的一串数字，循环最多转这么多圈。

```python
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
```

### 模型入口 chat()：不做转换的最小 SDK

循环只依赖一个 `chat()`。它用纯标准库直连 OpenAI 兼容接口的 `/chat/completions`，唯一值得强调的设计是：**不做任何格式转换**——模型返回的助手消息原样交还，`messages[]` 从头到尾只有一种格式。发给接口的请求体，就是这份历史本身：

```python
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
```

### 配件：工具、说明书与入口

还剩三样外围：一件工具、一份说明书、一个入口。工具 `get_weather` 是教学桩，返回固定数据；说明书 `TOOL_SCHEMA` 用 OpenAI function calling 格式告诉模型有哪些「手」可以用；入口把三块东西接起来：

```python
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
```

入口做三件事：验环境、提出一个问题、把 `run_agent` 的结果打印出来。`if __name__ == "__main__"` 是 Python 的固定写法，表示下面这段只在直接运行本文件时执行。

```python
if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )

    question = "北京今天适合跑步吗？"
    print(f"用户：{question}\n")
    print(f"Agent：{run_agent(question, TOOLS)}")
```

以上代码块按正文顺序放进一个文件（文件头补上 import、UTF-8 护栏与 `MAX_STEPS` 常量）、保存为 `ch02_agent_loop.py`；配好 `OPENAI_BASE_URL`（OpenAI 兼容接口地址，本地 Ollama 为 `http://localhost:11434/v1`）、`OPENAI_API_KEY`（可随便填）、`OCTOP_LEARN_MODEL`（模型名）三个环境变量，再执行 `python ch02_agent_loop.py` 即可运行。

```text
用户：北京今天适合跑步吗？

[第1步] get_weather({'city': '北京'}) -> {'city': '北京', 'weather': '晴', 'temp_c': 18, 'wind': '3级'}

Agent：北京今天晴，18°C，3级风，非常适合跑步。建议长袖速干衣，午后紫外线较强，注意防晒。
```

把这次运行画成图——建议先看图，再回头读代码：

![第 2 章典型运行轨迹：一次「北京适合跑步吗」的完整四拍](../assets/ch02-typical-run.svg)

试试问几个不同的问题，观察模型何时选择调用工具、何时直接回答：模型拥有「何时停」的判断权，这正是循环代码从不替它做决定的原因。

## 2.4 本章小结

- Agent loop = 一个 while 循环的四拍：问模型 → 看有无工具调用 → 执行并塞回结果 → 直到模型给出最终回答。
- **模型输出意图，代码执行意图。**模型决定「何时停」，循环决定「怎么跑」。
- `messages[]`、工具表、停止护栏，三样东西撑起全部。
- Octop 把它工程化为两条路径：进程内的原生专家（LangGraph + 中间件栈）与跨进程的托管专家（ACP + 每回合按需挂载的回环 MCP，最多六件）。
- 后面所有章节——专家、专家团、知识库、cron——都是往这个循环里加「原料」和「手」。

---

> **上一章**：[第 1 章 · 认识 Octop](ch01-what-is-octop.md)
> **下一章**：[第 3 章 · 会话与多用户](ch03-sessions-and-threads.md)
