# 第 13 章 · ACP 协议

> **本章 motto：大脑可以搬家，对话协议不变。**

![第 13 章主图：宿主与 runner 之间的一套对讲机规程](../assets/ch13-acp-protocol.svg)

> **本章要解决的问题**：第 2 章末尾说过，Octop 的专家有两条路径——原生的跑在自家进程里，托管的跑在**另一个进程**里。
> 可另一只「大脑」看不见 Octop 内存里的任何东西：读不到会话历史，摸不到内置工具，连「向用户请示」都够不着。
> 读完本章你会明白：**把它们重新接成一个整体的，是一套先握手、再立项、逐回合喊话的对话协议——ACP（Agent Client Protocol）。**

---

## 13.1 场景引入：隔街的顾问与一部对讲机

你在本部大楼办公，雇了一位极其聪明的顾问，但他的办公室在街对面：他有自己的电脑、自己的工具、自己的做事习惯。你既不能把手伸过马路替他敲键盘，也没法直接翻他的桌子——你们之间只有一部对讲机。要让合作不乱套，对讲机两端必须先约定一套通话规程：

1. 开机先对频道、互报代号：「我是总部，能听到吗？」——确认双方说的是同一种语言、同一个版本。
2. 立项：给这次合作编一个工单号，之后每次喊话都带上它，进展才不会串线。
3. 派活：把任务念给他。他一边干一边播报：「第一步做完了」「正在查资料」。
4. 请示：他要动用敏感东西（比如翻你的档案柜）之前，先在电台里请示；你回一句「允许」，他才继续。

注意两件事：顾问的「手」全在他那栋楼里——他的工具、他的文件你够不着，要把自己的资源借给他，只能通过协议一件件「寄」过去；决定「要不要请示」的是他，拍板的是你。

在 AI 工程里，这对隔街的搭档就是**宿主（host）与 runner**：宿主是 Octop 本体，runner 是宿主用子进程拉起来的另一个智能体——可能是 opencode、Claude Code 这类现成的大脑。那部对讲机就是 **ACP**：双方在 stdin/stdout 上按 JSON-RPC 的格式互发报文。

![第 13 章对讲机规程：initialize → session/new → session/prompt，播报与请示往回走](../assets/ch13-handshake.svg)

## 13.2 概念详解：先握手，再立项，然后逐回合喊话

一次 ACP 会话的完整时序长这样：

![第 13 章完整时序：三个阶段——握手立项、一个回合、权限与收尾](../assets/ch13-sequence.svg)

读图：宿主发出的都是**请求**（要应答），runner 发回的多是**通知**（只播报、不等待），唯独 `request_permission` 是反向请求。协议的请求箭头本来就有两个方向（还有 `fs/read_text_file`、`terminal/*` 这些客户端方法），只是 Octop 的宿主把「客户端能力」声明成空、没实现它们，于是反向只剩请示这一种——请示权在干活的一方。

**四步规程拆开看：**

- **initialize · 握手**：宿主报出自己支持的协议版本与能力，runner 回报自己的版本与能力（比如支不支持恢复旧会话）。版本对不上时**不会有人替你拍桌子**——runner 只是把「我最高是几版」告诉你，比对是宿主的活，一句 `if` 不对就抛错（13.4 会实测到这一点）。协议是契约，先验货再合作。
- **session/new · 立项**：创建一个会话，拿到 `sessionId`。此后宿主每次喊话都带上它；runner 若支持会话恢复，进程重启后还能凭它接着聊。
- **session/prompt · 派活**：一个回合一次。runner 收到消息后，在自己进程里跑的**仍是第 2 章那个循环**——问模型、调工具、看结果——只是循环的每一拍都以 `session/update` 通知流式播报回宿主：思考片段、正文增量、工具卡片的开始与完成。
- **request_permission · 请示**：runner 要动敏感工具时，把「想干什么 + 可选项」发给宿主并**挂起等待**；宿主选一个选项回过去，回合才继续。而硬黑名单（`rm -rf /`、`sudo rm -rf`、`mkfs`、`dd if=` 这类命令，以及工作目录之外的路径）不等用户拍板——聊天里留一条记录，随即按「拒绝」回过去。

### Octop 补的五道工序：协议管不了的那几件麻烦事

上面四步讲的是「对讲机怎么用」。可它只管通话，不管日子怎么过——隔壁那位在聊天窗口里看不见、要用的工具摸不着、一口气问两遍「行不行」会打架、重启一次就忘事、报上来的文件改动长得跟自家专家不一样。Octop 就在协议上补了五道工序，一道对付一个麻烦（代码散在 harness 与 infra 的 ACP 模块里）：

- **麻烦一：他在隔壁干活，聊天窗口里怎么看得见？**——**把整个回合当自家专家接进来（托管节点）**。他每隔一会儿播报一句，Octop 就把这句翻成聊天流里的一段字、一段思考、一张工具卡。用户看到的跟原生专家一模一样；只有代码知道，这些字其实是从对面那栋楼传过来的。（怎么接上去的，13.3 拆开讲。）
- **麻烦二：工具都长在 Octop 身上，他怎么摸得着？**——**开几扇小窗，让他隔着窗喊话（回环 MCP）**。知识库、专家委派、发文件、定时任务、记忆、插件，这些能力本来都活在 Octop 内存里，隔壁进程伸不进手。Octop 就把每类能力做成一个微型 MCP 服务（一个网址 + 一枚一次性令牌），每回合开头算一份「这回合该开哪几扇窗」的清单，随 `session/new`（或 `session/load`）一并交过去。最多六扇，而且按需开：选了知识库才有 knowledge、开了记忆才有 memory、有启用的插件才有 plugins。第 2 章说的「回环工具」，就是从这儿来的。
- **麻烦三：他一口气问两遍「行不行」，可窗口只放得下一块「待批复」的牌子，怎么办？**——**排队（权限队列）**。宿主端一个会话同时只挂一个待答复的请求；第二个硬挤进来，就会把第一个顶掉，第一个便永远等不到回话。Octop 加一把锁，让请示一个接一个办。（专家配置里还有个 `yolo` 开关，一开就整体免审——那就一件都不问。）
- **麻烦四：他重启一次，之前聊到哪儿就忘了？**——**留张纸条（会话索引）**。thread 和 `sessionId` 的对应关系写在磁盘上，重启后照着纸条把旧会话接回来，话不会断。
- **麻烦五：他报上来的文件改动，长得跟自家专家不一样？**——**换成同一种卡片（文件编辑卡）**。他用 diff 加路径汇报改了什么，Octop 把它还原成跟原生 `write_file` / `edit_file` 一模一样的聊天卡片，用户不必学两套看法。

换 runner 也一样：今天接 opencode、明天接 Claude Code，这五道工序照常转，**宿主这边一行代码都不用改**。

顺带把方向说清楚：本章讲的是「请人来」——Octop 当宿主（ACP client），外面的大脑当 runner。反过来也成立：`octop acp --agent main` 让 Octop 自己当 ACP server，Zed 这类编辑器来当宿主，把你的专家当成它编辑器里的编码助手（一个 ACP 会话对应一个 thread）。方法名、握手顺序一字不差，变的只是「谁的进程在对面」。

## 13.3 ACP 是怎么挂到 agent 上的

前面两节讲的是「管子两端怎么说话」。这一节回答一个更实际的问题：**这根管子是怎么接到 agent 身上的？**

先给结论，免得被术语绕晕：**这不是给 agent 装了个协议插件，而是把它的执行体整个搬到了隔壁进程。** 具体只有三步——挂牌子、换引擎、递行李。

![第 13 章挂载结构：一张标签、一根管子、三样行李](../assets/ch13-mount.svg)

### 第一步 · 挂牌子：三个字段，把执行体挪到门外

一个专家在库里就是一行记录。要让它走 ACP，只加三个字段：

```text
kind           = "managed"          # 这个专家由外部进程托管，不跑原生图
managed_runner = "claude_code"      # 交给谁：opencode / codebuddy / cursor_cli …
workspace_dir  = "/home/me/abc"     # 它在哪儿干活，文件就落在这儿
```

判断全靠这一行（`infra/agents/managed.py`）：

```python
def is_managed_agent(row):
    return getattr(row, "kind", None) == "managed"
```

用户这一侧毫无感知：同一个专家列表、同一个对话框、同一份历史记录。差别只藏在这行标签里——**像是给同一个人换了间办公室，门牌号没变。**

### 第二步 · 换引擎：runner 一栏有值，宿主就不编译原生图

宿主里本来有个「编译器」，会把专家编译成一张原生图（LangGraph + 中间件栈）。可它一旦看到 `managed_runner` 有值，就**不编译了**，改挂一张「遥控图」（`octop_harness/agent.py`）：

```python
# 有 managed_runner 就不建原生图，改挂一张只会转发消息的遥控图
managed_runner = (self._config.managed_runner or "").strip()
if managed_runner:
    self._base_graph = build_managed_graph(
        runner=managed_runner, cwd=..., checkpointer=...
    )
```

这张遥控图不发模型请求，只干一件事：**把话转给隔壁进程，再把隔壁的播报转回来。**

所以说「ACP 挂在 agent 上」其实说反了——**被挂上去的是 agent 本身**。Octop 这一侧退成一个前台：收消息、记历史、弹权限卡和文件卡，自己不算一个 token、不跑一圈循环。

### 第三步 · 递行李：每回合出发前，塞四个键进请求

子进程是个「外人」：它不知道你在跟谁聊，也不知道这一回合能用什么工具。所以每回合开跑前，宿主先执行一次 `attach_managed_turn`（`infra/agents/acp/turn.py`），往请求里塞四样东西：

| 键 | 装的是什么 | 俗称 |
|---|---|---|
| `acp_mcp_servers` | 这一回合该挂的 MCP 服务清单 | 工具清单 |
| `acp_session_mode` | ask / craft / plan | 干活模式 |
| `acp_permission_mode` | ask / yolo | 要不要审批 |
| `acp_prompt_note` | 几句补充交代（时间、时区、该用哪个工具） | 便条 |

调用点很具体，就在开流之前（`infra/agents/manager.py`）：

```python
req = self._prepare_stream_request(agent_id, request)
await attach_managed_turn(self, agent_id, req)   # 行李在这儿装
chunk_stream = self._harness_manager.stream(agent_id, req)
```

装完行李，harness 才去拉起子进程、`initialize` 握手、`session/new`（带上工作目录和工具清单）；如果这个 thread 以前聊过，先试 `session/load` 把旧会话续上，续不上再开新的。

### 最要紧的一层：为什么要开六扇「回环小门」

前面说「工具清单」，可工具到底在谁手里？

原生专家的工具——知识库检索、专家委派、发文件给用户、定时任务、记忆、插件——全都活在 Octop 的内存里。子进程看不见，也没法 `import`。这就是所谓**进程边界**：一条马路把两栋楼隔开了。

Octop 的办法很土但很有效：**把每类能力做成一个微型 HTTP MCP 服务，让子进程用 URL 调回来。**

- `octop-knowledge` —— 搜知识库（**选了知识库才挂**）
- `octop-agents` —— 把活再委派给另一个专家（**有可委派的专家才挂**）
- `octop-files` —— 把工作区里的文件发给用户
- `octop-cron` —— 定时任务与提醒
- `octop-memory` —— 长期记忆（**这个专家开了记忆才挂**）
- `octop-plugins` —— 启用中的插件工具（**有启用的插件才挂**）

![第 13 章回环小门：隔壁进程隔着 HTTP 调回 Octop 的能力](../assets/ch13-loopback.svg)

关键在「按需」和「带范围」两件事上：

- **按需**：不是无脑挂六扇。`attach_managed_turn` 每回合重新算一遍清单，没选知识库就没有 knowledge 这扇门，关掉某类工具下一回合门就消失。
- **带范围**：每扇门配一枚短期令牌，门后只认这个用户、这几个知识库。子进程拿不到数据库，**只能隔着门缝递话**。

这就是「给 agent 加工具」的真相：不是改 runner 的代码，而是给它一张**这一回合有效的通行证清单**。

### 收尾还有三件小事

挂完主体，还有三处体验补丁（`infra/agents/acp/__init__.py` 一起导出）：

- **权限队列**：给 `request_permission` 加一把锁。因为 Cursor 一个回合能连发两个请示，而宿主端只存一个待答复的坑位，第二个会顶掉第一个——加锁让它排队，谁也不许插队。
- **文件编辑卡**：把 runner 报上来的 diff 渲染成和原生 `write_file` / `edit_file` 一样的卡片，两种专家的体验不分裂。
- **工具名兼容**：兼容「先给标题后给状态」的播报顺序，否则聊天里会出现「未知工具」。

会话的寿命也顺手交代清楚：**一个 thread 对应一根管子**——映射落在工作目录的索引文件里，重启后凭它 `load_session` 续上；同一 thread 的回合有锁串行，不会两句话同时塞进一根管子。

还有一个容易误解的点：**技能包不是「递」过去的**。runner 只认自己那套目录习惯，所以 Octop 把技能包软链接到 `.claude/skills`、`.codebuddy/skills` 这类目录里（Windows 上退化成 junction）——像是把资料复印一份放进他的书柜，而不是每次谈话念给他听。

### 一张表看清两种专家

| | 原生专家 | 托管专家（ACP） |
|---|---|---|
| 循环跑在哪 | Octop 进程内 | 隔壁 runner 子进程 |
| 谁调模型 | 宿主的模型工厂 | runner 自己的模型 |
| 工具怎么来 | 直接编译进原生图 | 连接器 + 六扇回环门 |
| 文件在哪 | Octop 的工作区后端 | runner 的工作目录 |
| 审批在哪 | 中间件栈里拦 | `request_permission` + 权限队列 |
| 换实现要做什么 | 改代码、发版 | 换个 `managed_runner`（必要时连工作目录） |

所以「接入一个新大脑」不是写适配器，而是**填好 `kind` 与 `managed_runner`，再让它顺着管子说话**。

## 13.4 可运行示例：让脚本当宿主，去指挥一个真的 opencode

前面两节讲的是原理和挂载。这一节把它缩到最小，**并且真的跑起来**：写一个一百来行的脚本，自己当宿主，用 ACP 去指挥本机装好的 opencode——它是个真大脑，会真的读文件、真的执行命令。

跑之前只准备两件事：

```bash
npm i -g opencode-ai      # 装 opencode
opencode auth login       # 登录一次（没登录，握手之后它会让你去登）
```

先说清一件事：**为什么这一段不写 runner？** 因为 runner 那一侧正是别人已经写好的东西。opencode 自带一条 `opencode acp` 命令，一执行就变成一个守规矩的 ACP 服务，把 stdin/stdout 让出来收发报文。所以这一节只写宿主——也就是 Octop 在真实世界里真正负责的那一半。

完整文件一百来行，纯标准库。本节拆五步，每步先说「在干什么」，再贴代码。

### 先认符号：整篇只用到这几样

怕代码也别跳过这一节——这段程序没有类、没有框架、没有第三方库，用的就是下面九种写法：

| 你看到的 | 它的意思 |
|---|---|
| `def send(...):` | 定义一段流程，起名叫 `send`，括号里是它要接收的材料 |
| `return x` | 这段流程把 `x` 交回去，然后结束 |
| `if …:` / `else:` | 如果……就……／否则…… |
| `while True:` | 反复做，直到里面主动 `return` 或 `raise` 跳出去 |
| `for i, x in enumerate(清单, 1):` | 把清单一条条过一遍，`x` 是这一条，`i` 是它的序号（从 1 数起） |
| `msg.get("id")` | 从一条报文里取 `id` 这一栏，没有这一栏就当空 |
| `f"[宿主] {name}"` | 打印时把变量填进花括号的位置 |
| `try: … except …:` | 先试；真出错了，就转到 `except` 那段去交代 |
| `global proc` | 说明这段流程要改外面那个 `proc` |

另外，所有 `#` 后面的话都是给人看的**注释**，不参与运行。认完这九行，后面五段就没有生词了。

### 第 1 步 · 一根管子：先备好「说」的那一头

ACP 的全部物理载体就是一根管子：opencode 的 stdin 与 stdout。把它拉起来（第 5 步才拉）、往里说一句、往外听一句，就这三件小事。

先说这一段里都有谁：

- 顶上几行是**准备**：`import` 借四件工具（拼 JSON、找路径、开子进程、交代错误），`WORKDIR` 说在哪个文件夹里干活，`QUESTION` 是待会儿要问的那句话，`PROTOCOL_VERSION` 是「我只认第 1 版规程」，`proc` 先空着，等会儿把子进程放进去。
- `send()` 是**说**：把一条报文变成一行 JSON，写进 opencode 的 stdin。

「听」这里没有单独的「流程」，因为听只在等回答时才发生——它就写在下一段 `call` 的循环里，一行 `readline`。

```python
import json
import os
import subprocess
import sys

WORKDIR = os.path.dirname(os.path.abspath(__file__))  # 在脚本所在的文件夹里干活
QUESTION = "看看当前目录里有哪些文件，用一句话告诉我。"
PROTOCOL_VERSION = 1                                  # 只认第 1 版规程

proc = None                                           # 子进程，等会儿 main() 里填


def send(payload):
    """说：一条报文写成一行 JSON，写完立刻推出去。"""
    proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
    proc.stdin.flush()
```

`stdout` 是报文通道，只放 JSON；opencode 的运行日志走 `stderr`，两者天生分家，所以不用做任何过滤。真正要紧的只有那个 `flush()`——管道像个带盖的水箱，`write` 只是把话丢进去，不拧开盖子，对面就永远等不到：**说完不松发射键，对方听不见你**。

### 第 2 步 · 一个请求，等到它的回答

宿主这一侧有点反直觉：你发了请求，收到的却不一定是对它的回答——中间还夹着 opencode 的播报和请示。所以「发一个请求」不能写成「发一条、收一条」，得写成一个循环。

`call` 就干三件事：

1. **发**：把请求推过去，顺手带个编号 `req_id`；
2. **收**：一条一条读，读到**编号对上**的那条才收工；
3. **转**：读到的不对号，说明不是我要的应答（可能是播报，也可能是请示），交给 `handle` 先处理掉，回来接着读。

```python
def call(req_id, method, params):
    """发一个请求，然后一直读，直到读到编号对上的那条应答。"""
    send({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params})
    while True:
        line = proc.stdout.readline()  # 听：从管子那头读一行回来
        if not line.strip():           # 空行 = 对面把管子关了
            raise RuntimeError("opencode 把管子关了")
        msg = json.loads(line)         # 一行 JSON 变成 Python 字典
        if msg.get("id") == req_id:    # 编号对上：这条才是我的应答
            if "error" in msg:
                raise RuntimeError(msg["error"].get("message", "opencode 报错"))
            return msg.get("result", {})
        handle(msg)                    # 对不上：先当接线员转接
```

关键在于 `id`：宿主发出去的每条请求都带一个编号，opencode 的应答把这个编号原样带回来。**编号对上了**，就是我要的回复；**对不上**的也照收——可能是它主动来的播报（有 `method`、没有 `id`），也可能是它反过来向我要答复（有 `id`，但那是它自己的编号）。两种都交给第 3 步的接线员。我们这边只发三条请求，编号从 1 数到 3 就够。

### 第 3 步 · 接线员：播报就地打印，请示就地拍板

`handle` 相当于总机的接线员，只接两种电话，正好对应本章的两个方向：

- `session/update`：opencode 的**播报**。它不需要我们回话，转给 `show` 打印出来就行；
- `session/request_permission`：opencode 的**请示**。它挂在那儿等答复，于是调 `pick` 去问键盘前的人，再把结果按**同一个编号**发回去。

`pick` 里也没有魔法：把选项一条条列出来、读一次输入、按序号取 `optionId`。直接回车就取第一个——通常正是「允许一次」。

```python
def handle(msg):
    """总机接线员：播报就地打印，请示就地拍板。"""
    if msg.get("method") == "session/update":
        show(msg["params"]["update"])
    elif msg.get("method") == "session/request_permission":
        send({"jsonrpc": "2.0", "id": msg["id"], "result": {"optionId": pick(msg["params"])}})


def pick(params):
    """把选项摊开让键盘前的人选；回车 = 第 1 个（通常是“允许一次”）。"""
    options = params.get("options") or []
    print(f"\n[请示] 想执行：{params['toolCall']['title']}")
    for i, option in enumerate(options, 1):
        print(f"   {i}) {option['name']}")
    choice = input("   选一个（回车 = 1）：").strip() or "1"
    if not (choice.isdigit() and 1 <= int(choice) <= len(options)):
        choice = "1"                      # 乱输入就当第一个
    return options[int(choice) - 1]["optionId"]
```

注意 `session/request_permission` 是**反向请求**：opencode 发来一个带 `id` 的请求，我们回的不是新请求，而是同编号的 `result`。这就是本章开头说的「决定要不要请示的是他，拍板的是你」——拍板的现场，就在这几行里。

### 第 4 步 · 三种播报怎么读

`session/update` 的花样有十几种，教学版只认最要紧的三种：正文、思考、工具卡。两个小函数分工配合：

- `text_of` 只管一件事：把「一段文字」或「一串文字块」统一抠成纯文本。ACP 允许把一句话切成好几块一起发，所以它先问一句「你是列表吗」（`isinstance(content, list)`）；如果是一串，就把每块再交给自己抠一遍，最后用 `"".join(...)` 把抠出来的字接成一条。
- `show` 看 `sessionUpdate` 这一栏的标签，决定怎么打印：正文接着打（不换行）、思考另起一行加标记、工具卡打标题和状态。

```python
def text_of(content):
    """一块文字，或一串文字块，统一抠成纯文本。"""
    if isinstance(content, list):
        return "".join(text_of(block) for block in content)
    return content.get("text", "") if isinstance(content, dict) else ""


def show(update):
    """只认三种播报：正文、思考、工具卡；其余静静跳过。"""
    kind = update.get("sessionUpdate")
    if kind == "agent_message_chunk":                  # 正文：一块一块吐
        print(text_of(update.get("content")), end="", flush=True)
    elif kind == "agent_thought_chunk":                # 思考
        print(f"\n[思考] {text_of(update.get('content'))}")
    elif kind in ("tool_call", "tool_call_update"):     # 工具卡
        print(f"\n[工具] {update.get('title')} —— {update.get('status')}")
```

其余花样（可用命令列表、模式切换、计划……）`show` 一律不认识，静静跳过——**宿主不必懂全部，只要不漏掉要应答的**。而 `tool_call` 与 `tool_call_update` 被归到同一支，是因为同一个工具会先报「要开始了」、再报「做完了」，两次指的是同一张卡片。

### 第 5 步 · 三句话开跑

规程那三句话，在这里就是三次 `call`。`main()` 按顺序做五件事，正好是本篇的时间线：

1. `Popen` 把 `opencode acp` 拉起来，接管它的 stdin 与 stdout；
2. `call(1, "initialize", …)` 握手，然后**自己**比对版本（就是那行 `if`）；
3. `call(2, "session/new", …)` 立项，拿回会话编号；
4. `call(3, "session/prompt", …)` 派活，等这一回合跑完；
5. 关掉 stdin，让 opencode 自己退出。

最后那段 `try … except` 是**兜底**：不管出哪种错，都收成一行人话——没装 opencode 就提示先去 npm 装一个，别的错也只留一行，不甩一屏红色报错。

```python
def main():
    global proc
    proc = subprocess.Popen(
        ["opencode", "acp"],          # 官方 ACP 服务：把 opencode 变成一根听话的管子
        stdin=subprocess.PIPE,        # 我们往里写
        stdout=subprocess.PIPE,       # 我们往外读；它的日志走 stderr，不会混进来
        cwd=WORKDIR,
        encoding="utf-8",             # 按文本收发，中文不乱码
    )

    info = call(1, "initialize", {
        "protocolVersion": PROTOCOL_VERSION,
        "clientCapabilities": {"fs": {"readTextFile": False, "writeTextFile": False}, "terminal": False},
        "clientInfo": {"name": "learn-octop", "version": "0.1"},
    })
    if info.get("protocolVersion") != PROTOCOL_VERSION:  # 验货是宿主的活
        raise RuntimeError(f"版本对不上：opencode 只说到 v{info.get('protocolVersion')}")
    print(f"[宿主] 握手成功：{info['agentInfo']['name']} {info['agentInfo']['version']}")

    session_id = call(2, "session/new", {"cwd": WORKDIR, "mcpServers": []})["sessionId"]
    print(f"[宿主] 立项成功：{session_id}\n\n用户：{QUESTION}\n")

    result = call(3, "session/prompt", {
        "sessionId": session_id,
        "prompt": [{"type": "text", "text": QUESTION}],
    })
    print(f"\n\n[宿主] 回合结束：{result.get('stopReason')}")
    proc.stdin.close()  # 关管子，opencode 自己会退出


if __name__ == "__main__":  # 固定写法：直接运行这个文件才往下走
    try:
        main()
    except FileNotFoundError:  # 最常见的一种：机器上还没装 opencode
        sys.exit("没找到 opencode：先 npm i -g opencode-ai，再 opencode auth login")
    except RuntimeError as exc:  # 版本对不上、管子断了……都收成一行
        sys.exit(f"出错了：{exc}")
```

代码最后那个 `if __name__ == "__main__":` 是 Python 的固定写法，大意是「只有直接运行这个文件时才往下走」，照抄就行。

三个参数值得停一下：`clientCapabilities` 全报 `False`——我们没实现读写文件和终端，所以老实说不会，opencode 就不会派这类活给我们（对应 13.2 那句「宿主把客户端能力声明成空」）；`prompt` 是个**内容块列表**，纯文本也要包成 `{"type": "text", ...}`；而 `protocolVersion` 那一行最容易被误会，下面单独说。

**握手这一步，opencode 不会替你验货。** 实测：你对它报 `protocolVersion: 2`，它不会报错，只会回一句「我最高是 1」。也就是说版本对不上时**不会有人拍桌子**，得宿主自己比对——所以上面才多那行 `if`。Octop 那边是同一句话（`octop_harness/acp/service.py`）：`if initialized.protocol_version != PROTOCOL_VERSION: raise ACPSessionError(...)`。协议只规定「双方把版本报出来」，**验货是宿主的第一句代码**。

把五块按顺序拼进一个文件、存成 `ch13_open.py`，然后：

```bash
python ch13_open.py
```

（模型说什么取决于你的 opencode 登录了哪家；这里是一次示意的输出）

```text
[宿主] 握手成功：OpenCode 1.14.22
[宿主] 立项成功：ses_9f3c1a...

用户：看看当前目录里有哪些文件，用一句话告诉我。

[工具] bash —— pending

[请示] 想执行：bash
   1) 允许一次
   2) 这次不行
   选一个（回车 = 1）：

[工具] bash —— completed
这个目录里有 4 个文件：ch13_open.py、README.md 等。

[宿主] 回合结束：end_turn
```

把这次运行画成图——建议先看图，再回头读代码：

![第 13 章典型运行：脚本当宿主，opencode 当 runner](../assets/ch13-typical-run.svg)

几处可以自己动手试的地方：

- **把 `PROTOCOL_VERSION` 改成 `2` 再跑**：第一句就 Game Over（「版本对不上：opencode 只说到 v1」）。注意 opencode 自己一声不吭，是那行 `if` 拦下来的——协议只负责把版本报出来，验货的活归宿主。
- **在请示处输入 `2`**：走「这次不行」那条路，观察 opencode 把「被拒绝」当成工具结果消化掉，换一种说法收尾——协议不需要为「拒绝」做任何特殊安排。
- **换一句需要多步的任务**：比如「统计这个目录下所有 .py 文件一共多少行」，看工具卡一张接一张地刷出来。

如果 opencode 的权限配置是「全部放行」，你就看不到请示那几行——把它的审批调成「询问」，这段代码原样就能用。**协议不变，变的只是对面那位愿不愿意问。**

## 13.5 本章小结

- ACP 解决的是「大脑搬出进程后怎么继续协作」：initialize 握手验版本 → session/new 立项拿 id → session/prompt 逐回合派活，全程 stdin/stdout 上的 JSON-RPC。
- runner 内部仍是第 2 章那个循环；循环的每一拍以 session/update 通知流式播报，宿主只当「接线员」。
- 敏感工具先请示：request_permission 把回合挂起，宿主拍板后继续；硬黑名单（`rm -rf /` 这类危险命令、目录外路径）不等拍板，直接按拒绝回。
- Octop 的五道工序：托管节点翻译事件流、最多六件回环 MCP 弥补跨进程、权限队列串行化请示、会话索引支持重启恢复、文件编辑卡统一体验。
- 挂载其实只有三步：`kind = managed` + `managed_runner` 把执行体换到隔壁进程；`attach_managed_turn` 每回合递上工作目录、工具清单与规矩；六扇回环小门让 runner 隔着 HTTP 借到宿主内存里的能力。
- 方向可以反过来：出站是 Octop 当宿主接外部智能体，入站是 `octop acp` 让 Octop 当 ACP server（Zed 等编辑器来驱动它）——同一套方法名，两个方向。
- 换 runner 不换协议——今天接 opencode、明天接 claude_code，宿主一行不用改。大脑可以搬家，对话协议不变。

---

> **上一章**：[第 12 章 · 自动化：定时任务与主动关怀](ch12-automation-cron.md)
> **下一章**：[第 14 章 · 多用户与安全](ch14-multiuser-and-security.md)
