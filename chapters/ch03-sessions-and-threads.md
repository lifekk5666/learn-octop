# 第 3 章 · 会话与多用户

> **本章 motto：每个对话都是一间独立的房间。**

![第 3 章主图：登记簿与三间客房](../assets/ch03-sessions-and-threads.svg)

> **本章要解决的问题**：模型自己什么都不记得——上一轮说过的话，这一轮它一无所知；
> 两个用户同时提问，上下文还可能互相「串台」。
> 读完本章你会明白：**让对话连续、让多用户互不打扰的，不是模型，而是一张「房号 → 历史」的登记表。**
> 这是 Octop 多用户能力的地基：dashboard、CLI、IM 里的每一段对话，都住在这样一间独立的房间里。

---

## 3.1 场景引入：酒店前台的登记簿

想象一家不大的酒店。前台有一本登记簿，每位客人入住时，前台都会在簿子上开一行记录，再把对应房间的钥匙递出去：

1. 客人 A 报上身份：「我上次住过。」前台翻登记簿：「A，301 房」，递出 301 的钥匙。
2. 客人 B 第一次来。前台另起一行：「B，302 房」。
3. A 第二天回来续住，前台一查，递出的还是 301——**绝不会**给他另开一间新房。
4. 客房部进 301 打扫，只见到 A 的行李；302 里是 B 的。两间房的物品永不混放。

注意两件事：

- **登记簿只记「谁住哪间房」**，不记行李；行李都放在各自的房间里。查到就复用，查不到才开新房。
- **前台认的是登记簿上那一行记录，不是客人的脸。** 同一行记录不管来几次、从哪个门进来，都会被领进同一间房。

LLM 服务就是这家「随退随清」的酒店：模型的上下文窗口是一间用完即抹的客房，每一轮对话结束，模型什么都不记得。真正让对话连续、让两个用户互不打扰的，是代码里的前台、登记簿和一间间客房——

![第 3 章双通道：两个用户，两条互不可见的对话通道](../assets/ch03-two-lanes.svg)

在 AI 工程里，这件事有个精确的说法：**对话的记忆不属于模型，属于房间。**
而房间的门牌号，就是本章的主角 `thread_id`。

## 3.2 概念详解：登记簿、房号与流水账

拆开看，支撑「多用户、多话题、互不串」的只有三个数据结构：

| 结构 | 角色 | 类比 |
|---|---|---|
| `session_key` | 登记簿上的一行：哪个专家、哪条通道、哪个对象、哪种聊天，四段拼成唯一键 | 登记簿上的一行 |
| `thread_id` | 一段独立对话的房号，形如 `thr_` 开头的一串唯一编号 | 房卡号 301 |
| `thread 历史` | 这个房间里发生过的全部消息，逐条落盘 | 房间里的行李 |

「四段键」说白了，就是登记簿上每一行要写清的四件事：

1. **哪位专家**——这间房归谁管。同一段对话只认同一位专家，换一位专家就得另开一间房。
2. **哪条通道**——客人从哪个门进来：网页控制台、命令行，还是飞书、QQ 这类聊天软件。
3. **哪位客人**——进门和你说话的人是谁：在控制台里是你的账号，在飞书里是你的飞书号，群里则是那个群。
4. **哪种聊天**——一对一私聊，还是一群人的群聊。

这四件事用冒号串成一行，就是登记簿上的一行：`expert-a:dashboard:u1:dm`——专家 `expert-a`、网页控制台、用户 `u1`、一对一私聊。换成飞书，只是字换了：`expert-a:feishu:ou_9f8c:dm`——同一位专家，换了个门，登记簿上另起一行。

为什么这四件事就够防串台？**任何一件不同，就是另一行登记、另一间房**：同一个人用控制台和用飞书，是两段对话；同一个飞书号，私聊和群里也是两间房。四件事完全一样，前台才会把你领回同一间房。

（代码里 `make_key(agent, channel, subject, chat)` 的四个参数，就是这四件事；参数名不用记，对得上就行。）

前台（会话注册表）只有两个日常动作：**查到就复用**，直接返回绑定的 `thread_id`；**查不到就新建**，开一间新「房」、登记一行、再把房号递回去。偶尔还有第三个动作：**reset（退房换新）**——同一行登记指向一间全新的房，旧对话就此封存，这就是「开个新对话」按钮的全部含义。

一轮对话的完整流程，按顺序走下来是这样：

![第 3 章一轮对话的完整时序：从登记到落盘](../assets/ch03-one-turn.svg)

读图：模型从头到尾只见得到**这一个房间**的消息。隔离不是模型的本事，而是入口在拼上下文时只给了它一间房——所谓多用户，就是「谁的历史都不多给」。

还要回答一个设计问题：**隔离的单位为什么是 thread，而不是用户？** 因为一个用户常常同时开着几个话题——旅游一个房间、做饭一个房间。按对话切分，粒度才刚好：切得太粗（按用户），不同话题互相污染；切得太细（按消息），就失去连续性了。

### Octop 把这套动作工程化成了登记簿 + 流水账

上面的 dict 是原理。Octop 是多用户平台，同样的动作在生产环境里长成了两个部件（都在概念层面）：

- **会话注册表（ThreadRegistry）**：维护 session_key → thread_id 的绑定，提供三个动作——`get_or_create`（查到复用、查不到新建）、`reset`（退房换新）、`rebind`（把登记行指向另一间房）。内部用一把锁保证两个请求同时抵达时，不会被塞进同一间新房。
- **流水账（thread_messages）**：每轮的用户消息和助手回复按 thread_id 带序号逐条追加落盘；载入时按房号取回，范围可裁剪，进程重启后房间照旧。

还有一处统一：dashboard、CLI、MCP 这些进程内通道，和飞书、企微这类 IM 通道，全部折算成同一种 session_key 走同一本登记簿——「哪个专家 + 哪条通道 + 哪个对象 + 哪种聊天」四段拼出一行的唯一键。

于是与第 2 章接轨：那个 while 循环每拍拿到的 `messages[]`，正是按房号取回的持久化历史——真实 Octop 里循环读的是自己按 thread 落盘的存档（checkpoint），流水账则是给控制台回看历史准备的投影，两者同以 thread_id 对号。**上一章讲循环怎么跑，本章讲它跑在谁的房间里。**

## 3.3 可运行示例：用两个文件开一家小酒店

完整文件 168 行（六块代码 133 行 + 文件头 23 行 + 空行 12 行），纯标准库、无第三方依赖（文件头的 `import json / os / sys / threading / urllib.request / uuid` 与 UTF-8 护栏在正文中省略，自己拼文件时补上即可）。本节把它拆成六步——每步先说清「这一步在干什么」，再贴对应的代码；文末附一次典型运行。

这家酒店的家当分两处放：一本**登记簿**（`registry.json`，记「谁住哪间房」），一排**客房**（`rooms/` 目录，每间房一个 `.jsonl` 流水账文件）。登记簿和行李分开存——这正是真实 Octop 的形状：ThreadRegistry 管 `session_key → thread_id`，流水账按 thread 逐条追加。

### 第 1 步 · 房号与门牌：常量与三个小函数

先准备三样最简单的零件。`f"..."` 是 f-string——把变量填进字符串的模板；`uuid.uuid4()` 生成一段几乎不可能重复的随机编号，取前 8 位当房间号尾数。

```python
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
```

注意两点：房号**永远由前台生成**（`thr_` 开头，和真实 Octop 的房号长得一样），客人不能自己编——给线程起名叫 `thread-A` 是教学妥协，真实系统里房号是登记簿发出来的；四段键 `make_key(...)` 与源码里的写法一模一样——`expert-a:dashboard:u1:dm` 读作「专家 a 的控制台上，用户 1 的私聊」。

### 第 2 步 · 登记簿：两个前台动作，一把排队锁

登记簿是个 dict，落盘成 `registry.json`。`get_or_create` 里出现了一把 `LOCK`——`threading.Lock()` 是 Python 自带的排队队伍：多位客人同时冲到前台时，`with LOCK` 保证一次只办一位。

```python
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
```

`get_or_create` 的「第一眼……第二眼」不是重复啰嗦：第一眼让大多数请求不排队、直接拿房；第二眼是排队时的安全检查——你排队的瞬间，前面的人可能刚给同一个 session_key 开完新房，不回头看一眼，两位客人就住进同一间房了。真实 ThreadRegistry 用的是同一套「快查 + 持锁复查」。`reset` 对应控制台上的「开个新对话」按钮：登记行改指新房，**旧房不拆**——旧对话封存，随时可以回看。

### 第 3 步 · 客房流水账：一行一条消息

`.jsonl` 是「每行一个 JSON」的文件格式：像流水账，一行一行往后写，天然带顺序。`open(..., "a")` 里的 `"a"` 是追加模式——新内容接到文件末尾，老内容一动不动；每轮对话追加两行（用户一行、模型一行），和真实系统里 `thread_messages` 表的存法一样：一条一条往后加。

```python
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
```

如果像上一版示例那样把整本酒店每回合全量重写一遍，A 房写入时 B 房的历史也会被卷进来；现在改成**只追加、不动旧账**——A 房写文件时，B 房的文件一个字节都不碰。这既是「隔离」最直白的样子，也是真实系统的存法。

### 第 4 步 · 模型入口 chat()：与第 2 章同一个入口

它和第 2 章几乎逐行相同，只少了一个 `tools` 字段。要点不变：**发给模型的 `messages` 里有什么，模型就只知道什么。**

```python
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
```

### 第 5 步 · 一轮对话的五拍

五拍没变：拿房号、搬行李、新消息进房、整房发模型、落盘。但每拍现在都对上了真实的部件——拍 1 是登记簿，拍 2 和拍 5 是流水账。

```python
def chat_turn(registry, session_key, user_text):
    """一轮完整对话，固定五拍。连续感来自第 1、2 拍，隔离感也来自第 1、2 拍。"""
    thread_id = get_or_create(registry, session_key)           # 拍 1) 前台：拿房号
    history = load_history(thread_id)                          # 拍 2) 客房：行李搬回来
    history.append({"role": "user", "content": user_text})     # 拍 3) 新消息进房
    reply = chat(history)["content"]                           # 拍 4) 整房发给模型
    append_turn(thread_id, user_text, reply)                   # 拍 5) 两行流水当场落盘
    return reply
```

想最快体会「记忆住在哪」，做个关灯实验：把拍 2 换成发一个空列表 `[]`、只带新消息——上下文瞬间清零，模型立刻「失忆」。灯（历史拼接）一关，房间就黑了。

### 第 6 步 · 入口与剧本：交错对话 + 一次 reset

入口做四件事：验环境、建档案柜、载入登记簿、跑剧本。剧本上半场是 A、B 两位客人交错提问；下半场 B 点了「开个新对话」（reset），再问「我们刚才聊了什么？」——新房是空的，模型应该答不上来。

```python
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
```

以上六块按正文顺序放进一个文件（文件头补上 import 与 UTF-8 护栏）、保存为 `ch03_sessions.py`；配好 `OPENAI_BASE_URL`（OpenAI 兼容接口地址，本地 Ollama 为 `http://localhost:11434/v1`）、`OPENAI_API_KEY`（可随便填）、`OCTOP_LEARN_MODEL`（模型名）三个环境变量，再执行 `python ch03_sessions.py` 即可运行。

（回复内容因模型而异；「不串台」由代码保证，与模型无关；房号 `thr_` 后面的编号每次运行都不同）

```text
（https://api.example.com/v1，登记簿：ch03_rooms/registry.json）

── expert-a:dashboard:u1:dm ────────────
用户：我想去日本旅游，帮我推荐一个城市。
模型：推荐京都。秋天有红叶，古寺和庭园在这个季节最好看。

── expert-a:dashboard:u2:dm ────────────
用户：我想学做红烧肉，讲讲关键步骤。
模型：选肥瘦相间的五花肉，先焯水去腥，再炒糖色，小火炖四十分钟收汁。

── expert-a:dashboard:u1:dm ────────────
用户：我刚才说想去哪个国家旅游？
模型：日本。你刚才提到想去日本旅游，我推荐了京都。          ← 记得自己房里的事

── expert-a:dashboard:u2:dm ────────────
用户：我跟你提过旅游的事吗？
模型：没有。我们目前只聊过红烧肉。                          ← 别的房间，看不见

── B 点了「开个新对话」：reset(expert-a:dashboard:u2:dm) ────────
   登记行改指新房 thr_9f3c21de，旧房行李原样封存

── expert-a:dashboard:u2:dm ────────────
用户：我们刚才聊了什么？
模型：这是我们对话的开始，我还不了解之前聊过什么。          ← 新房是空房间
```

跑完后到 `ch03_rooms/` 里看一眼：一本 `registry.json`，`rooms/` 下三间客房——A 房一个 `.jsonl`，B 房 reset 前后各一个。重跑脚本：A 房还留着上次的对话，B 房只剩 reset 之后那一轮——进程重启，房间犹在；reset 换房，旧账封存。这正是真实系统里 thread 历史持久化的雏形。

把这次运行画成图——建议先看图，再回头读代码：

![第 3 章典型运行轨迹：两间房交错对话，互不串台](../assets/ch03-typical-run.svg)

### 真实存储长什么样：同一套账，换了个抽屉

真实 Octop 不开 JSON 文件，它把上面这两本账记进**数据库**里——默认是 SQLite（账本就是电脑上的一个文件），流量大了也可以换 PostgreSQL（独立的数据库服务器）。但账本的形状，和本章一模一样：

| 教程版 | 真实版 | 记的东西 |
|---|---|---|
| `registry.json` 登记簿 | `sessions` 表（另有 `threads` 表记房间信息） | 一行 = `session_key → thread_id`，和登记簿一模一样 |
| `rooms/<房号>.jsonl` 流水账 | `thread_messages` 表 | 一行一条消息，带 `seq` 序号，按房号排好 |
| （教程版没有） | `checkpoints.sqlite` | 引擎每走一步的「现场快照」，对话从半路接上就靠它 |
| 整个 `ch03_rooms/` 目录 | SQLite 一个文件 / PostgreSQL | 账本住的地方 |

两个容易误会的地方，说清楚就通了：

- **「消息是 JSON」这件事没变**，只是从「一个文件里很多行」变成「数据库里很多行」——每条消息的 JSON 原样装进一个叫 `message_json` 的列里，好比信装进信封：抽屉换了，信还是那封信。
- **数据库替我们做了三件手工活**：两个人同时开房不会把账写乱（事务兜底），进程重启账也不丢（落盘），用户多、流量大了可以换 PostgreSQL 扛（教程版一个人用，一个文件就够）。

**再说那本「现场快照」**：`checkpoints.sqlite` 和前面两本账不太一样。登记簿和流水账记的是「聊了什么」，它记的是「引擎此刻走到了哪」——每跑一步，就把整段对话的完整现场拍一张快照存下来：消息、工具的中间状态、运行进度，一样不落。它有三个用处：

- **续聊**：下一轮对话时，引擎靠房号取出这本快照接着推理——第 2 章那个循环读的正是它；
- **续命**：进程崩了、服务重启，下一句还能接着聊，因为每一步都已落盘——第 1 章「重启即重建」的地基；
- **回退**：快照是一步一步存的，可以退回到某一步重新走——重试和排查问题时的底牌。

它和流水账的关系，一句话：**流水账是给控制台看的账单，快照是引擎自己用的完整现场记录。**账单由现场记录而来，但只看账单恢复不了现场——所以两本都得存。教程版只演了账单（`registry.json` + `.jsonl`），现场快照要到这一格才补上。

![第 3 章真实存储：同一套账，换了个抽屉](../assets/ch03-real-storage.svg)

读图：左边是本章开的小酒店，右边是真实 Octop 的账，**左右一一对应**——登记簿对 `sessions` 表，流水账对 `thread_messages` 表；真实版多出来的只有 `checkpoints.sqlite` 这本「现场快照」。所以你在本章学会的「登记簿 + 流水账」不是玩具：真实系统只是把它们从文件挪进了数据库，叫法和形状都没变。

## 3.4 本章小结

- LLM 没有记忆；「多轮对话」是代码在每轮把该 thread 的历史重新拼进上下文。**记忆属于房间，不属于模型。**
- 隔离的单位是 `thread_id`，不是用户：一个用户可以同时开多个话题房间，互不污染。
- 登记簿与行李分开存：登记簿记 `session_key → thread_id`（四段键，`thr_` 房号由前台生成），行李按房落成 `.jsonl` 流水账、逐行追加。
- 会话注册表只做三件事：查到复用、查不到新建（get_or_create，持锁双检）、退房换新（reset，旧房封存）。
- 每轮对话固定五拍：拿房号 → 搬行李 → 新消息进房 → 整房发模型 → 落盘。
- Octop 用 ThreadRegistry + thread_messages 把这套动作工程化——账本在数据库里（默认 SQLite，可选 PostgreSQL），消息的 JSON 存在表的一列里；dashboard、CLI、IM 全部走同一本登记簿。
- 除账本外还有一本 `checkpoints.sqlite` 现场快照：每跑一步拍一张完整现场，负责续聊、续命、回退——账单给人看，快照给引擎恢复用。

---

> **上一章**：[第 2 章 · Agent Loop](ch02-agent-loop.md)
> **下一章**：[第 4 章 · 专家 Experts](ch04-experts.md)
