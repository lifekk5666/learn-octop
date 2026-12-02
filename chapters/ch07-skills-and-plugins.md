# 第 7 章 · 技能与插件

> **本章 motto：能力不内置在脑子里，插上才会用。**

![第 7 章主图：一张菜单，两个后厨——模型只认菜单上的名字](../assets/ch07-skills-and-plugins.svg)

> **本章要解决的问题**：第 2 章的循环里有一张 `TOOLS` 工具表，但工具从哪来？只能写死在同一个文件里吗？
> 外部世界的能力——别的程序、别的服务器、别的专家——怎么接进来？
> 读完本章你会明白：**模型看得见的从来不是函数本体，而是一份「name + schema」的声明；
> 接入能力的本质，就是把声明摆上桌，再把名字路由到真实的执行处。**

---

## 7.1 场景引入：一张菜单，两个后厨

想象一家只有一张餐桌的小餐馆。店里没有真正的厨房——只有服务员、一张菜单和两扇后门：菜单上没有菜，只有菜名和一句话介绍（「番茄牛腩饭 · 本店现做」「杨枝甘露 · 隔壁甜品店配送」）。你按名字点了「杨枝甘露」——服务员看了一眼名字，推开右边的后门：这道甜品由隔壁蛋糕店配送；如果点的是牛腩饭，他推开左边那扇门——店里自己的灶台，现做。

![第 7 章菜单与两个后厨：内置与外部，模型看不见区别](../assets/ch07-two-kitchens.svg)

注意两件事：**菜单不会做菜**——它只是「名字 + 一句话说明」的清单，菜做得好不好，菜单一个字都没提；决定「点什么」的是你，把单子送进正确后厨的是服务员——菜单上甚至不写每道菜走哪扇门，那是服务员的目录，不是你的。

LLM 就是那位顾客。递菜单、查路由的服务员，就是本章的主角——**注册与分发层**。在 AI 工程里，这件事有个精确的说法：**能力靠声明接入，靠路由执行。**

## 7.2 概念详解：一份声明的四步旅程

第 2 章说过：模型输出意图，代码执行意图。本章补上中间那环——**意图里的「工具名」是怎么从真实世界来的**。一份能力从接入到被执行，固定走四步：

![第 7 章一份声明的四步旅程：注册 · 注入 · 点单 · 路由](../assets/ch07-four-steps.svg)

读图：前两步发生在模型「说话」之前——注册与注入是代码的事；后两步发生在模型「说话」之后——点单是模型的事，路由是代码的事。虚线回到第 3 步：结果塞回上下文后，模型接着决定下一单点什么，这正是第 2 章那个循环的另一半。

**支撑这套机制的是三个构件：**

| 构件 | 角色 | 类比 |
|---|---|---|
| 声明（name + description + schema） | 模型唯一能看见的部分：叫什么、干什么、要什么参数 | 菜单上的菜名和一句话介绍 |
| 分发路由表 | 名字 → 真实执行处的映射，模型看不见 | 服务员手里的门牌目录 |
| 协议边界 | 跨进程调用时约定的握手、列菜单、点单三件事 | 服务员与隔壁店对接的订单流程 |

**两道工程细节**（没有它们，菜单会「点不动」）：

- **名字要合法。**多数 LLM 接口只认 `^[a-zA-Z0-9_-]{1,64}$` 这样的工具名，中文名字会被直接拒收。Octop 的做法是把非法字符规范化（中文转拼音），再把原名以「[原名: …]」写进描述里——路由不受影响，模型和人都还能看懂。
- **菜单要可靠。**工具服务器可能宕机、可能返回一大串工具。稳妥的做法是逐个服务器独立加载——一家外卖店打烊，不能让整张菜单报废；同时把正在使用的服务器工具排到菜单前面——因为有些模型接口会对过长的工具列表悄悄截断。

### Octop 的工程化形态

原理只有一张菜单，Octop 把「接入」工程化成了三种插法，最后都汇进同一张 tools 列表。每种插法只回答一个问题：

![第 7 章三种插法：技能 · 插件 · MCP 服务器，汇成统一菜单](../assets/ch07-three-plugs.svg)

- **怎么教模型「某类事情该怎么做」？**——**技能（Skill）**：一个带 `SKILL.md` 声明（名称 + 一句话用途）的文件夹，连同附带的脚本与资料一起装进专家工作区的 `skills/` 目录。它不是代码钩子，而是把「某类事情该怎么做」整理成模型可以随取随用的操作手册，整本塞进 system prompt——Octop 出厂自带一个技能管理技能，每位原生专家开机时自动同步（团队主持人与托管专家跳过）；外部技能可以从压缩包、Git 仓库或技能市场导入，安装时做安全校验：限制文件数与总体积、拒绝路径穿越和符号链接、不执行包里的代码。
- **怎么让一段外部代码变成工具？**——**插件（Plugin）**：一份 `plugin.yaml` 声明身份（id、版本、kind ∈ tool / skill / hook / channel、entry 入口文件），入口模块在 `setup(ctx)` 里调用 `ctx.tool("名字", 函数, description=…)` 把函数注册成工具；宿主统一做上文的名称规范化。kind 为 hook 的插件不注册工具，而是往第 2 章说的中间件栈上叠一层。
- **怎么接外面的工具服务器？**——**MCP（Model Context Protocol）**：把「外部工具服务器」标准化的协议——客户端先 `initialize` 握手协商协议版本，再 `tools/list` 拿声明式菜单，最后 `tools/call` 按名字点单，结果统一包在 content 里带回，失败时带 `isError` 标记；传输层可以是独立进程的 stdio，也可以是 HTTP。MCP 服务器不需要自己写：社区有大量现成的（文件、搜索、地图、数据库……），一行命令就能拉起。Octop 把自家能力也包装成一排微型 MCP 服务，在托管专家每个回合开始前按需挂载——知识库、专家委派、文件、定时任务、记忆、插件；甚至「调用另一位专家」本身也被声明成三个 MCP 工具。这正是第 2 章埋下的伏笔：六件「回环工具」就是六份菜单。

无论内置函数、插件、还是远端 MCP 服务器——**在模型眼里，它们都是菜单上的一行名字。**

## 7.3 可运行示例：内置、技能、插件、现成 MCP，四路汇成一张菜单

完整文件约 230 行，纯标准库、无第三方依赖（MCP 服务器由 npx 现场拉起官方的 `@modelcontextprotocol/server-filesystem`，首次运行会自动下载，需要联网）。正文各段都省掉了文件头，自己拼文件时先把这一段抄到最上面——**缺了它们，后面每一段都会报「名字没定义」**：

```python
# 文件头：抄到 ch07_tools.py 最上面
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import runpy
from datetime import datetime
from pathlib import Path

MAX_STEPS = 6
```

一位助理同时挂着四种行头：

| 行头 | 来源 | 在代码里的形态 |
|---|---|---|
| 内置工具 `now` | 第 2 章的原味：函数直接写在代码里 | `BUILTIN` 字典：函数 + 手写 schema |
| 技能「跑步顾问」 | SKILL.md 说明书包 | 整本塞进 system prompt，不上菜单 |
| 插件 `get_weather` | plugin.yaml + setup(ctx) | 两个文件落盘，宿主装载 |
| 文件工具 ×14 | 现成 MCP 服务器 | `npx` 一行命令拉起 |

### 第 1 步 · 内置与技能：最老的两路

内置工具就是第 2 章的写法——函数本体和说明书都手写在代码里。技能则是写给模型的说明书包：SKILL.md 声明（名称 + 一句话用途）加正文。注意两者的本质区别：**工具是模型点单的「手」，技能是模型随手翻的「手册」**——手册不注册进菜单，它整本进入 system prompt，模型每一回合都带着它思考。

```python
def now():
    """查当前时间（内置工具：函数本体和声明都手写在代码里）。"""
    return {"time": datetime.now().strftime("%H:%M")}


# 来源一 · 内置：第 2 章的原味——函数本体和 schema 都手写在代码里
BUILTIN = {
    "now": (now, {"name": "now", "description": "查询当前时间",
                  "parameters": {"type": "object", "properties": {}, "required": []}}),
}

# 来源二 · 技能：SKILL.md 说明书包——不上菜单，整本塞进 system prompt
SKILL_MD = """\
---
name: running-advisor
description: 判断今天是否适合跑步
---

# 跑步顾问手册
1. 下结论前先调用天气工具拿真实数据，不要凭感觉。
2. 气温 18–28°C 且风力不超过 4 级 → 适合跑步；否则给出替代建议。
3. 结论要附一条穿衣提醒。
"""
```

技能和内置工具只差一步之遥，却是两条完全不同的路：内置工具的「声明」进菜单，模型想用必须点单；技能的「正文」进 system，模型每一回合都带着它思考——不上菜单，不用点单。

### 第 2 步 · 插件：一个自带名片的文件夹

先把「插件」这个词落成具体的东西：**一个文件夹，里面一张名片 + 一段代码。**

- 名片是 `plugin.yaml`：写清我是谁（`id`）、什么版本、属于哪一类（`kind`）、入口文件在哪（`entry`）。
- 代码是入口文件：里面必须有**一个叫 `setup(ctx)` 的函数**，这是全世界的插件宿主都认的名字。

宿主不认识这个文件夹，也不读它的源码，只按名片找过去，把一只「手」递给 `setup`，剩下的事插件自己办。教程把这两个文件内嵌成字符串，由宿主落到磁盘再装载：

```python
PLUGIN_YAML = """\
id: weather-plugin
version: 0.1.0
kind: tool
entry: weather_plugin.py
"""

PLUGIN_SOURCE = '''\
def get_weather(city: str):
    """查询城市今天的天气。教学桩：返回固定数据。"""
    return {"city": city, "weather": "晴", "temp_c": 18, "wind": "3级"}


def setup(ctx):
    """插件入口：宿主装载时调用一次，ctx.tool 把函数登记成工具。"""
    ctx.tool("get_weather", get_weather, description="查询某个城市今天的天气")
'''
```

名片里四行各管一件事，少一行都装不上：`id` 和 `version` 是必填项（真实宿主缺了就报错），`kind: tool` 说「我是来提供工具的」（另外三种是 skill / hook / channel），`entry` 指出入口文件是 `weather_plugin.py`。

注意插件代码自己**不知道宿主是谁**：它只认识那只被递进来的「手」`ctx`，也只按 `ctx.tool(名字, 函数, description=…)` 这一个约定说话。宿主换来换去，插件一行不改——这就是「名片 + 入口」的意义。

### 第 3 步 · 插件宿主：装载三连

宿主这边只有一条流水线：**读名片 → 把入口文件跑一遍 → 调它的 `setup(ctx)`**。这一段比前面几段更像「编程」，所以先把会遇见的六个词认掉：

| 你看到的 | 它的意思 |
|---|---|
| `class PluginContext:` | 画一张「手」的图纸；`PluginContext()` 是照图纸造一只真的出来 |
| `def __init__(self):` | 造出来时自动跑一次的准备动作（这里用来摆好两只空抽屉） |
| `self.schemas` / `self.dispatch` | 这只手自己的两只抽屉；`self` 就是「我自己」 |
| `fn.__annotations__` | 函数签名上写的参数名——`city: str` 里的那个 `city` |
| `runpy.run_path(文件)` | 把一个 `.py` 文件当脚本跑一遍，返回它里面定义的名字（一个字典） |
| `namespace["setup"]` | 从那个字典里取出名叫 `setup` 的函数 |

先看插件拿到的那只「手」。它只做两件事：造出来时摆好两只空抽屉，`tool()` 往抽屉里放东西：

```python
class PluginContext:
    """插件在 setup(ctx) 里拿到的那只「手」：两只抽屉，一只放声明，一只放函数。"""

    def __init__(self):
        self.schemas = {}   # 名字 -> 声明（唯一会摆到模型面前的东西）
        self.dispatch = {}  # 名字 -> 函数（永远留在进程里执行）

    def tool(self, name, fn, description=""):
        """插件调用这一句 = 把一道菜写进菜单。"""
        params = {}
        for arg in fn.__annotations__:            # 函数签名上写了哪些参数
            if arg != "return":                   # return 是返回值，不算参数
                params[arg] = {"type": "string"}  # 教学版：参数一律当字符串
        self.dispatch[name] = fn                  # 函数本体，留在进程里
        self.schemas[name] = {                    # 只有这份声明会上桌
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": params,
                           "required": list(params)},
        }
```

一句话记住这个类：**`tool()` 把「函数」和「声明」拆进两只抽屉**——模型永远只看得到 `schemas`，`dispatch` 那半它一辈子也看不见。所以「插件能不能被点到」，取决于有没有调用过 `ctx.tool`，跟函数写得多好无关。

接着是装载。声明是平铺的 `key: value`，先写个小函数把它读成字典（真实宿主用 PyYAML，还能读嵌套结构、校验必填字段）：

```python
def read_manifest(path):
    """把平铺的 key: value 逐行读成字典。"""
    manifest = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if ":" in line:
            key, value = line.split(":", 1)   # 只从第一个冒号切开
            manifest[key.strip()] = value.strip()
    return manifest
```

装载本体只有三句：读名片、跑入口、递手。

```python
def load_plugin(plugin_dir):
    """装载三连：读名片 -> 把入口文件跑一遍 -> 调它的 setup(ctx)。"""
    manifest = read_manifest(plugin_dir / "plugin.yaml")   # ① 读名片
    entry = plugin_dir / manifest["entry"]                 # ② 名片指向的入口文件
    namespace = runpy.run_path(str(entry))                 #    跑一遍，拿到里面定义的名字
    ctx = PluginContext()
    namespace["setup"](ctx)                                # ③ 递手：插件自己登记自己
    return ctx
```

三句各是什么：

1. `read_manifest(...)` 拿到名片内容，`manifest["entry"]` 就是 `weather_plugin.py`；
2. `runpy.run_path(...)` 把那个文件当成一个脚本从头跑一遍（跟 `python weather_plugin.py` 差不多，只是不把结果丢掉），返回一个字典：文件里定义了哪些名字、分别是什么。`setup` 就在这个字典里。
3. `namespace["setup"](ctx)` 把字典里名为 `setup` 的函数取出来，递上那只「手」——**插件自己登记自己**，宿主从头到尾没读过 `get_weather` 的代码。

`runpy.run_path` 是这一段唯一有点「魔法」的地方，也不神秘：它做的事就是「执行这个文件」。真实 Octop 的 `octop_harness/plugins/loader.py` 用的是 `importlib` 三步（`spec_from_file_location` → `module_from_spec` → `exec_module`），多做的一件事是把模块登记进 `sys.modules`，好让插件能写 `from .helpers import …` 这种相对导入——多文件插件才需要。我们这份单文件插件，`runpy` 一行就够，效果一样。

自己写插件装不上时，先回来看这三处：

- 报 `FileNotFoundError`：名片里 `entry` 写的文件名和磁盘上不一致（连大小写、`.py` 后缀都要对上）。
- 报 `KeyError: 'setup'`：入口文件里没有叫 `setup` 的函数——`runpy` 返回的字典里根本没有这个名字。
- 装上了却点不到：多半是漏了 `ctx.tool(...)` 那一句。工具没登记进 `schemas`，菜单上就没有这道菜，模型自然点不到。

还有一类插件不走 `ctx.tool`：`kind: hook` 的插件往第 2 章的中间件栈上叠一层（真实 `ctx.middleware(...)`）。本演示从简，只做 `kind: tool`。

### 第 4 步 · MCP 客户端：协议三句话

MCP 服务器不用自己造：`npx -y @modelcontextprotocol/server-filesystem <目录>` 一行命令，官方文件服务器就绪——十几个文件工具（读、写、列目录、搜索……），且只许在启动时圈定的目录里动手，自带围栏。客户端只要会说协议三句话，stdio 上每次一行 JSON。`subprocess.Popen(..., text=True, encoding="utf-8")` 让子进程的 stdin/stdout 直接收发字符串，不用自己处理字节。先看请求帧：

```python
class ManagedMCPClient:
    """现成 MCP 服务器的最简客户端：握手、拿菜单、点单（真实源码同名类是 async 版）。"""

    def __init__(self, command):
        self.command = command
        self.proc = None
        self.tools = []
        self._id = 0

    def _rpc(self, method, params):
        """发一条 JSON-RPC 请求，读一行回包。"""
        self._id += 1
        req = {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params}
        self.proc.stdin.write(json.dumps(req) + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())
```

`_rpc` 是唯一的机械部分：请求编号自增，写一行 JSON 到子进程 stdin，从 stdout 读一行回包。帧式就这么简单——stdio 传输上，一次一来一回。

再说协议三句话：

```python
    def start(self):
        """① 握手 + ② 拿菜单：spawn 子进程，initialize 后列工具。"""
        self.proc = subprocess.Popen(self.command, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, text=True, encoding="utf-8")
        self._rpc("initialize", {"protocolVersion": "2024-11-05",
                                 "capabilities": {},
                                 "clientInfo": {"name": "learn-octop", "version": "0"}})
        self.tools = self._rpc("tools/list", {})["result"]["tools"]

    def call_tool(self, name, arguments):
        """③ 点单：按名字调用，结果取 content[0].text。"""
        result = self._rpc("tools/call", {"name": name, "arguments": arguments})
        return result["result"]["content"][0]["text"]

    def aclose(self):
        """收尸：结束服务器进程。"""
        self.proc.terminate()
```

`start()` 一口气做完前两句话：spawn 子进程、`initialize` 握手（报协议版本，服务器回身份）、`tools/list` 拿到一排 `name + inputSchema` 声明（一台就报了 14 个文件工具）；`call_tool` 是第三句话——按名字点单，结果包在 `content[0].text` 里带回。真实源码里同名类 `ManagedMCPClient` 是 async 版（依赖 langchain_mcp_adapters，116 行），形状与这里一致；版本协商、isError 标记等细节一笔带过——**记住三句话就够了：握手、拿菜单、点单。**

### 第 5 步 · 装配：四路汇成一张菜单

装配函数是本章的心脏：内置、插件、MCP 三种来源在这里汇成同一张菜单（`schemas`，给模型看）和同一张路由表（`dispatch`，代码用）。插件的那两只抽屉，就是在这里被第一次拆开用掉的：

```python
def build_tool_table(builtin, plugin, server):
    """工具来源汇成一张菜单：schemas 给模型看，dispatch 供代码路由。"""
    dispatch = {}
    schemas = []
    for name, (fn, schema) in builtin.items():      # 来源一：内置 —— 第 2 章原味
        print(f"  [装配] {name} <- 内置函数（第 2 章原味）")
        dispatch[name] = fn
        schemas.append({"type": "function", "function": schema})
    for name, fn in plugin.dispatch.items():        # 来源二：插件——先掏函数抽屉
        print(f"  [装配] {name} <- 插件（进程内函数）")
        dispatch[name] = fn                         # 函数进路由表
        schemas.append({"type": "function",          # 声明进菜单（同一只手的另一只抽屉）
                        "function": plugin.schemas[name]})
    for tool in server.tools:                       # 来源三：MCP 服务器
        print(f"  [装配] {tool['name']} <- MCP 服务器（外部进程）")
        def call_tool(_name=tool["name"], **arguments):   # 默认参数定义时绑定，避开闭包陷阱
            return server.call_tool(_name, arguments)
        dispatch[tool["name"]] = call_tool
        schemas.append({"type": "function", "function": {
            "name": tool["name"],
            "description": tool.get("description", tool["name"]),
            "parameters": tool.get("inputSchema", {"type": "object"})}})
    return dispatch, schemas
```

MCP 服务器的声明稍作翻译就长成了插件工具同款形状；技能不进这张表——它在入口处整本塞进 system。有一个 Python 细节值得停下：循环里定义 `call_tool` 时用默认参数 `_name=tool["name"]` 绑定——默认参数在**定义时**求值，避开「闭包共享同一个变量」的经典陷阱。这是真实项目里包装循环变量的标准写法。

### 第 6 步 · 循环照旧

模型入口 `chat()` 与第 2 章几乎逐字相同——变的只是菜单从参数传入：

```python
def chat(messages, tools):
    """把 messages 和工具菜单发给模型，返回它的助手消息（原样，可能带 tool_calls）。"""
    body = json.dumps({"model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
                       "messages": messages, "tools": tools}).encode("utf-8")
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]
```

第 2 章的 `chat` 从模块常量读工具菜单；现在菜单来自装配层，改从参数传入——返回值不变：助手消息要么带着 `tool_calls`（模型想动手），要么只带 `content`（模型想说话）。四拍循环也一字未改：

```python
def run_agent(question, dispatch, schemas, skill="", max_steps=MAX_STEPS):
    """第 2 章的四拍循环，一字未改——变的只是工具从装配层传入、技能塞进 system。"""
    messages = []
    if skill:
        messages.append({"role": "system", "content": skill})
    messages.append({"role": "user", "content": question})
    for step in range(1, max_steps + 1):
        msg = chat(messages, tools=schemas)   # 拍 1：问模型点什么单
        messages.append(msg)                  # 助手消息原样进历史
        if not msg.get("tool_calls"):         # 拍 4：不再点单 = 最终回答
            return msg.get("content") or ""
        for call in msg["tool_calls"]:        # 拍 3：分发层按名字路由
            name = call["function"]["name"]
            args = json.loads(call["function"]["arguments"] or "{}")
            print(f"[Agent] 点单：{name}({args})")
            result = dispatch[name](**args)   # 模型看不见这行背后是哪个后厨
            print(f"[Agent] 收到：{result}")
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result, ensure_ascii=False)})
    return "(已达最大步数，强制停止)"
```

`dispatch[name](**args)` 这一行就是全部的执行路由——模型看不见这行背后是内置函数、插件函数还是外部服务器进程。这正是菜单模式的价值：**换工具来源，不动循环。**

### 第 7 步 · 入口：把四路接起来

入口做四件事：落盘插件、圈 MCP 围栏、装配菜单、跑循环：

```python
if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit("请先设置环境变量 OPENAI_BASE_URL（本地 Ollama 为 http://localhost:11434/v1）")

    plugin_dir = Path(tempfile.mkdtemp(prefix="octop_learn_plugin_"))  # 给插件造个空文件夹
    (plugin_dir / "plugin.yaml").write_text(PLUGIN_YAML, encoding="utf-8")          # ① 名片
    (plugin_dir / "weather_plugin.py").write_text(PLUGIN_SOURCE, encoding="utf-8")  # ② 入口（名字要对上 entry）
    plugin = load_plugin(plugin_dir)                                               # ③ 装载三连

    note_dir = Path(tempfile.mkdtemp(prefix="octop_learn_notes_"))     # MCP 围栏目录
    note = note_dir / "note.txt"
    note.write_text("周四下午三点部门例会，记得带上周报。", encoding="utf-8")

    server = ManagedMCPClient(["npx", "-y",
                               "@modelcontextprotocol/server-filesystem", str(note_dir)])
    try:
        server.start()                                                 # 握手 + 拿菜单
        dispatch, schemas = build_tool_table(BUILTIN, plugin, server)  # 四路汇成一张菜单
        question = (f"现在几点了？北京今天适合跑步吗？另外读一下我的便签 "
                    f"{note}，告诉我里面写了什么。")
        answer = run_agent(question, dispatch, schemas, skill=SKILL_MD)  # 技能整本进 system
        print(f"\nAgent：{answer}")
    finally:
        server.aclose()  # finally 保证服务器进程总会被收尸
```

`try/finally` 保证服务器进程总会被收尸；围栏目录里预先放了一张便签，等模型用文件工具去读。

把开头那段文件头抄上，再把后面各段按正文顺序接下去，存成 `ch07_tools.py`；配好 `OPENAI_BASE_URL`（OpenAI 兼容接口地址，本地 Ollama 为 `http://localhost:11434/v1`）、`OPENAI_API_KEY`（可随便填）、`OCTOP_LEARN_MODEL`（模型名）三个环境变量，再执行 `python ch07_tools.py` 即可运行（首次运行 npx 会自动下载 MCP 服务器包，需要联网）。

（具体措辞取决于模型自己的判断；首次运行 npx 会自动下载服务器包，稍等片刻）

```text
  [装配] now <- 内置函数（第 2 章原味）
  [装配] get_weather <- 插件（进程内函数）
  [装配] read_text_file <- MCP 服务器（外部进程）
  ……（文件服务器共报 14 个工具，此处略）

[Agent] 点单：now({})
[Agent] 收到：{'time': '14:23'}
[Agent] 点单：get_weather({'city': '北京'})
[Agent] 收到：{'city': '北京', 'weather': '晴', 'temp_c': 18, 'wind': '3级'}
[Agent] 点单：read_text_file({'path': 'C:\\Users\\...\\note.txt'})
[Agent] 收到：周四下午三点部门例会，记得带上周报。

Agent：现在是 14:23。北京今天晴，18°C，3级风——按跑步顾问手册正处在理想区间，适合跑步，
记得穿轻便透气的运动服。你的便签写着：周四下午三点部门例会，记得带上周报。
```

把这次运行画成图——建议先看图，再回头读代码：

![第 7 章典型运行轨迹：同一轮点了内置、插件、现成 MCP 三道菜](../assets/ch07-typical-run.svg)

试试把 `PLUGIN_SOURCE` 里 `ctx.tool` 那一行注释掉再运行：插件装上了，但没登记进菜单，模型就永远点不到 `get_weather`。反过来，把启动命令里的 `@modelcontextprotocol/server-filesystem` 换成任何别的现成 MCP 服务器，循环一个字都不用改——**能力靠声明接入，靠路由执行。**

## 7.4 本章小结

- 能力接入走固定四步：声明式注册（name + schema）→ 注入 tools 列表 → 模型按名字点单 → 分发层路由到真实执行处。
- **能力靠声明接入，靠路由执行。**模型看得见菜单，看不见后厨；内置函数、插件函数与外部 MCP 服务器在模型眼里没有区别。
- 四路来源同台：内置（函数 + 手写 schema，第 2 章原味）、技能（SKILL.md 整本进 system，不上菜单）、插件（plugin.yaml + ctx.tool）、现成 MCP 服务器（一行命令拉起）——最终汇成同一张菜单。
- MCP 客户端只做协议三件事：initialize 握手、tools/list 拿菜单、tools/call 点单——服务器是现成的，客户端五十行就够；真实源码里同名类是 async + 第三方依赖版，形状一致。
- Octop 的三种插法——技能（SKILL.md 说明书包）、插件（plugin.yaml + ctx.tool）、MCP 服务器——最终汇成同一张菜单；托管专家每回合挂载的六件回环工具，就是六份菜单。
- 工程细节两道：非法工具名规范化（原名写进描述），以及逐服务器独立加载、防菜单截断。

---

> **上一章**：[第 6 章 · 子智能体与委派](ch06-subagents-and-delegation.md)
> **下一章**：[第 8 章 · 知识库：RAG](ch08-knowledge-base-rag.md)
