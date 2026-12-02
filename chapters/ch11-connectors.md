# 第 11 章 · 连接器 Connectors

> **本章 motto：外部世界的每个 API，都是一根待插的电线。**

![第 11 章主图：外部 API 插进连接器插线板，LLM 只看得见说明书](../assets/ch11-connectors.svg)

> **本章要解决的问题**：第 2 章的循环给了模型一双手，但那双手只能干脚本里写死的事。真实的用户要 agent 查文档、读邮件、订机票——外部世界有成千上万个 HTTP 接口，总不能一个个手写。
> 读完本章你会明白：**把任意一个外部 API 变成模型能调用的工具，靠的不是魔法，而是一层薄薄的包装：API + 说明书（schema）→ 连接器包装 → 注入工具表。**
> 这层包装就是连接器（Connector）——Octop 接入外部世界的全部秘密。

---

## 11.1 场景引入：办公室的插线板

想象你新搬进一间办公室：墙上有一排插孔，桌上一台电器都没有。打印机、咖啡机、投影仪——每台电器自带一根插头，**插上就能用**；你不需要拆开打印机研究它的电路，只要保证插头和插孔的规格对得上、说明书摆在旁边。再想象办公室新来的天才助理（LLM）有个怪癖：**他只看得见摆在自己桌上的清单，看不见墙上的插孔**——咖啡机再好，只要没插电、没把说明书递到他桌上，在他的世界里这台机器就不存在，他甚至会一本正经地告诉你「本办公室没有咖啡」。

于是你的工作变成三步：

1. **挑电器**：这周需要打印机（写文档）、咖啡机（搜资料）、投影仪（读邮件）。
2. **插插头**：把电器接上电——这步是「接线」，接完就不用再管。
3. **摆说明书**：把「咖啡机怎么用、什么时候用」写成一张卡片放到助理桌上——这步决定他**会不会用、用得对不对**。

LLM 就是这位助理：模型天生只会生成文字，外部能力必须以「工具说明书」的形式摆进它的上下文，而真正「插电」（发出 HTTP 请求）的，是连接器这层代码。注意两件事：模型从不直接碰网络——它输出的只是意图（「我要调 search_my_docs，关键词填三季度复盘」），真正发 HTTP 请求的是连接器，第 2 章那句「模型输出意图，代码执行意图」在这里第二次出场；没插的电器不存在——工具表里没有的工具，模型连「自己不会」都意识不到，agent 能力的边界，就是你插了多少根电线。

**没有连接器，会怎样？** 值得亲手试一次：不挂任何工具，直接问模型「北京今天天气怎么样」。它会回你一段像模像样的答案——温度、湿度、风力一应俱全，甚至能编出一段格式完美的 JSON。问题是你没法验证，因为它**根本没联网，那些数字是从训练语料里「回忆」出来的**。连接器要做的，就是把「猜」换成「查」。

顺带解释一个常见误会：模型不会告诉你「我没有这个工具」。它压根不知道工具这回事——桌上的清单里没有，它就当世界上没有，于是继续一本正经地编。这就是「没插的电器不存在」。

## 11.2 概念详解：从一根电线到一件工具

把一个外部 API 变成模型手里的工具，固定走四步——前三步是「装修」，每个工具只做一次；从「注入工具表」开始才是每个回合的日常：

![第 11 章一根电线的四步：外部 API → 说明书 → 包装 → 注入工具表](../assets/ch11-four-steps.svg)

读图：整个链路里，**只有「按需决策」这一拍是模型说了算**：接不接电线由你，用不用电线由它。

**撑起连接器的只有三样东西：**

| 结构 | 角色 | 类比 |
|---|---|---|
| 工具 schema | 名字 + 描述 + 参数表，模型唯一能「看见」的部分 | 摆在助理桌上的说明书卡片 |
| 适配函数 | 把「模型友好的一组参数」翻译成「一次真实 HTTP 调用」的薄代码 | 插头里的那几根线 |
| 工具表注入 | 把工具挂进第 2 章那张 TOOLS 表，模型才有得选 | 把电器插上电 |

**两道纪律**（没有它们，连接器会变成「事故发生器」）：

- **描述是写给模型看的，不是写给人的。**模型选不选这个工具、参数填得对不对，几乎完全取决于 schema 里的几句话。描述含糊，模型要么不用、要么乱用；描述写清「什么时候该用、参数填什么」，模型就会用对。
- **失败要接得住。**外部 API 会超时、限流、改版。工具要把失败翻译成「模型能读懂的一句话」塞回上下文（比如「服务暂时不可达，请如实告知用户，不要编造」），而不是让异常炸掉整个循环。

这两道纪律听起来抽象，换成两行对照就明白了。**同一件工具，两种说明书：**

| 说明书怎么写 | 模型会怎么做 |
|---|---|
| 「搜索工具」 | 拿不准该不该用；参数靠猜，常常填成「关键词」这种废话 |
| 「在用户自己的腾讯文档里按关键词搜文档……问『帮我找找我的资料』时调用；通用知识不要调用」 | 看到「我的文档」就去搜，看到「法国首都」就不动它 |

**同一件失败，两种交代：**

| 不翻译（异常直接往上抛） | 翻译成一句人话 |
|---|---|
| `URLError: <urlopen error timed out>`，循环崩掉，用户看到一屏报错 | 「腾讯文档暂时不可达，请如实告诉用户没查到，不要编造标题」 |

### Octop 把连接器工程化成了「目录 + 几种插头」

上面那个迷你包装只是原理。Octop 是给很多人一起用的平台，同一件事到了真环境里，就长成了**一个目录 + 几种插头**。四件事，一件一个问题：

![第 11 章目录 + 插头形态：选一种 → 试探针 → builder 拼装 → 注入](../assets/ch11-catalog.svg)

- **几十种连接器，怎么让人接得过来？**——**先摆一个目录**。目录里现在有 30 种：腾讯文档、腾讯会议、飞书、企业微信、QQ 邮箱、百度地图、Notion、滴答清单……每种只登记三样东西——**怎么验明身份**、**归哪一类**（办公、知识、出行、效率……）、**要用户填哪几个框**。验身份的写法代码里备了八种（个人令牌、OAuth、授权码、API Key、邮箱授权码、会话 Cookie、API 凭证、自定义字段），眼下目录里实际用上五种。用户那边看到的事就简单了：挑一个、填几个框，完事；填完的框怎么变成一次真实调用，是平台要操心的。
- **同样是包一层，插头为什么还分几种？**——因为对面服务方的本事不一样，插头得跟着变：
  - `remote`（11 种）：人家自己就开了 MCP 的门（腾讯文档、Notion、腾讯会议……），我们只要把地址和凭证头拼好递过去。
  - `gateway`（17 种）：人家只有传统 API（QQ 邮箱、百度地图……），那就在我们这边用 Python 写个适配器，把「列工具、调工具、验凭证」三个口子补齐，硬包成 MCP 的样子。
  - `stdio`（目前只有语雀）：现成的 MCP 程序，像 `npx yuque-mcp`，当子进程拉起来，用标准输入输出跟它对话。
  - `internal`（目前只有企查查）：Octop 自己架一个 MCP 端点（`/api/internal/mcp/…`）再转给上游，为的是把鉴权收在平台这一侧，不散到每个用户手里。
- **什么时候才真正通电？**——**agent 一启动就接线**。新建或恢复一个 agent 时，builder 把这个人「开着」的连接器逐个翻成一份 MCP 服务配置，交给 harness 塞进工具表。服务名统一叫 `种类__实例ID`；`gateway` 和 `internal` 这种走本地回环的，还要额外配一枚这个实例独有的内部令牌——相当于自家门禁卡，`remote` 则直接用服务方发的 Token。模型看到的工具名还带服务前缀（网关适配器拼成 `种类__实例ID_工具名`），目录里的 `allowed_tools` 还能再筛一层：**接进来十件，只摆出三件**，主动权在配置手里。
- **怎么防住「菜单上有、一点就挂」？**——**先试灯，再入库**。凭据存下来之前先探一次：真连一下对方、真列一遍工具清单，插头插对了才放进门。探的时候还分得清两种病——**钥匙不对**（401/403，标成认证失败）、**路不通**（超时、断流，标成连接问题）。否则用户拿着一把好钥匙，被反复要求重填，只会越填越糊涂。

## 11.3 可运行示例：把腾讯文档插成第一根电线

完整文件约 176 行，仍然只用标准库（文件头的 4 行 import 与 UTF-8 护栏在正文中省略，自己拼文件时补上即可）。它把**腾讯文档的 MCP 服务**（`https://docs.qq.com/openapi/mcp`）包装成一件工具：模型给一个关键词，连接器去用户的腾讯文档里搜，把标题和链接带回来。没有 Token 也能跑：示例会走一份离线演示数据，代码路径完全一样。

为什么挑腾讯文档？因为它是 Octop 目录里 `remote` 插头的代表——服务方自己就提供 MCP 端点，我们要做的只是拼好 URL 和凭证头，剩下的「握手、列工具、调工具」全在这条链路上发生。看懂这一段，大半的 `remote` 连接器也就看懂了。

本节把它拆成五步——每步先说清「这一步在干什么」，再贴对应的代码；文末附一次典型运行。

### 第 1 步 · 连接器：把腾讯文档 MCP 包装成一件工具

连接器本体干三件事：握手、发一次 `tools/call`、把结果摘成模型能读懂的几行。MCP 说到底就是「JSON-RPC over HTTP」，手写一个二十几行的迷你客户端，比引第三方库更能看清原理：

```python
TENCENT_DOCS_MCP = "https://docs.qq.com/openapi/mcp"
TENCENT_DOCS_TOKEN = os.environ.get("TENCENT_DOCS_TOKEN", "").strip()
SESSION_ID = ""  # 服务端发的「访客卡」，第一次响应后才有


def _json_or_sse(raw):
    """MCP 有时回 JSON，有时回 SSE；两种都拆成字典。"""
    if "data:" in raw:  # SSE 每行长这样：data: {...}，取最后一条
        raw = [line[5:] for line in raw.splitlines() if line.startswith("data:")][-1]
    return json.loads(raw) if raw.strip() else {}
```

`_json_or_sse` 是个「两种包装都认」的拆包器：同一个接口，有时回一段普通 JSON，有时回 `event: message` 加 `data: {...}` 的 SSE 流。少了这一步，后面的 `json.loads` 就会当场炸掉。

拆包器有了，还得有人去送信。`_post` 就是那个邮差，一次只做四件事：**拼头**（告诉对方「我送的是 JSON」「两种回包我都收」「这是我的凭证」）、**带卡**（上次给的访客卡，有就带上）、**发信**（把报文打成字节流 POST 出去）、**记卡**（把响应头里新发的访客卡存下来，下一封信接着用）。所以后面三个动作——握手、报到、点单——全都是调它三次，只是包裹不同。

```python
def _post(payload):
    """MCP 的每个请求都长一个样：拼头 → 发出去 → 拆包。"""
    global SESSION_ID
    headers = {"Content-Type": "application/json",
               "Accept": "application/json, text/event-stream",
               "Authorization": "Bearer " + TENCENT_DOCS_TOKEN}
    if SESSION_ID:
        headers["Mcp-Session-Id"] = SESSION_ID
    req = urllib.request.Request(TENCENT_DOCS_MCP, method="POST",
                                 data=json.dumps(payload).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        SESSION_ID = resp.headers.get("Mcp-Session-Id") or SESSION_ID
        return _json_or_sse(resp.read().decode())


def call_tool(name, arguments):
    """一次完整的工具调用：握手 → 报到 → 点单。"""
    _post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
           "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                      "clientInfo": {"name": "learn-octop", "version": "0.1"}}})
    _post({"jsonrpc": "2.0", "method": "notifications/initialized"})
    reply = _post({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                   "params": {"name": name, "arguments": arguments}})
    if reply.get("error"):
        raise RuntimeError(reply["error"].get("message", "MCP 调用失败"))
    return [p.get("text", "") for p in reply.get("result", {}).get("content", [])
            if p.get("type") == "text"]
```

这段是协议细节，**看不懂可以先跳过**——只要记住它干三件事：**握手**（`initialize`）、**报到**（`notifications/initialized`）、**点单**（`tools/call`）。真实项目里这层有官方 SDK 代劳。

真要读，三处细节值得看：`Authorization` 统一补成 `Bearer xxx`（腾讯文档的 MCP 端点只认这种写法，缺了会回 401）；服务端在响应头里发的 `Mcp-Session-Id` 要带回后续请求，像进门前台递给你的一张访客卡；`tools/call` 的返回值是一串 `content` 块，只取 `type == "text"` 的那些。

还有个小语法：`global SESSION_ID` 的意思是「下面要改的是外面那个变量」——不写它，Python 会以为你在函数里新建了个同名变量，那张访客卡就永远记不住。

再往上，就是真正摆在模型桌上的那件工具：

```python
def _pick_docs(node):
    """不看层级一路往下扫，收下所有「有标题又有链接」的字典。"""
    docs = []
    if isinstance(node, dict):
        title = node.get("title") or node.get("file_name") or node.get("name")
        url = node.get("url") or node.get("file_url") or node.get("link")
        if title and url:
            docs.append({"title": title, "url": url})
        node = list(node.values())  # 再往下钻一层
    if isinstance(node, list):
        for item in node:
            docs += _pick_docs(item)
    return docs


OFFLINE_DOCS = [
    {"title": "Q3 业务复盘（离线演示）", "url": "https://docs.qq.com/doc/DEMO_Q3"},
    {"title": "周报模板 v2（离线演示）", "url": "https://docs.qq.com/doc/DEMO_WEEKLY"},
]


def search_my_docs(keyword):
    """连接器本体：给一个关键词，换回腾讯文档里的条目。"""
    if not TENCENT_DOCS_TOKEN:  # 没配 Token：走离线数据，示例随时能跑
        print("[连接器] 未配置 TENCENT_DOCS_TOKEN，返回离线演示数据")
        return {"docs": OFFLINE_DOCS}
    try:
        texts = call_tool("manage.search_file", {"search_key": keyword})
        parsed = [json.loads(t) for t in texts if t.strip().startswith(("{", "["))]
        docs = _pick_docs(parsed)[:5]  # 最多五条，够模型用了
        print(f"[连接器] search_file('{keyword}') -> {len(docs)} 条")
        return {"docs": docs} if docs else {"docs": [], "note": "接口通了，但没解析到标题和链接"}
    except Exception as exc:  # 失败也必须是一句模型能读懂的话
        print(f"[连接器] 腾讯文档不可达（{type(exc).__name__}），返回降级结果")
        return {"error": f"腾讯文档暂时不可达：{type(exc).__name__}",
                "hint": "请如实告诉用户没查到，不要编造文档标题或链接。"}


TOOLS = {"search_my_docs": search_my_docs}
```

`manage.search_file` 是腾讯文档 MCP 提供的真实工具名（Octop 目录里圈定的十个工具之一），参数叫 `search_key`——不同服务商同一件事用不同词，这正是「适配」要干的活。`_pick_docs` 看着绕，其实只干一件事：**别信返回结构**。字段可能叫 `title/url`，也可能叫 `file_name/file_url`，与其写死路径，不如整棵树扫一遍，捞出「既有标题又有链接」的条目（外层再截到五条）。

四道防线也都在里面：没 Token 就用离线数据（示例永远跑得起来）；只留标题和链接（原始返回可能几十 KB）；`except` 兜住所有异常；失败时回一句模型能读懂的话，而不是让异常炸穿循环。

### 第 2 步 · 工具说明书（schema）：模型唯一能「看见」的部分

说明书才是灵魂——模型只读这几行字就决定用不用、怎么用：

```python
TOOL_SCHEMA = [{
    "type": "function",
    "function": {
        "name": "search_my_docs",
        # 纪律一：描述写给模型看。它读这几行字决定「用不用、怎么用」。
        "description": (
            "在用户自己的腾讯文档里按关键词搜文档，返回标题和链接。"
            "用户问「帮我找找我的文档」「我写过的那份资料」时调用；"
            "通用知识、闲聊不要调用。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "搜索关键词，如「三季度复盘」"},
            },
            "required": ["keyword"],
        },
    },
}]
```

注意描述里的三句话各管一件事：**能干什么**（搜腾讯文档、返回标题和链接）、**什么时候用**（用户问自己的资料）、**什么时候别用**（通用知识、闲聊）。第三句最容易被漏掉，可它恰恰是「法国首都不该搜文档」的判据。

试试把描述改成一句含糊的「搜索工具」，再问同样的问题——观察模型什么时候开始犹豫、乱填参数甚至拒用。你会亲眼看到：**模型世界里的「电器好不好用」，一半取决于插头，一半取决于说明书。**

### 第 3 步 · 模型入口 chat()

照例没有新东西：与第 2 章几乎逐字相同——唯一的变化是工具菜单改从参数传入（第 2 章从模块常量读取，本章由入口显式传入），返回值不变：助手消息原样交还：

```python
def chat(messages, tools=None):
    """第 2 章的模型入口：给一段历史，回一条助手消息。"""
    body = {"model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"), "messages": messages}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "not-needed")},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]
```

### 第 4 步 · 最小循环：与第 2 章一模一样，一行不改

四拍循环一字未改，变的只是工具表里多了一件真家伙：

```python
def run_agent(question, tools, schemas):
    """第 2 章的四拍循环，一字未改——变的只是工具表里多了一件真家伙。"""
    messages = [{"role": "user", "content": question}]

    for _ in range(6):                       # 最多来回六趟，防止死循环
        msg = chat(messages, tools=schemas)  # 拍 1：问模型下一步干什么
        messages.append(msg)                 # 助手消息原样进历史
        if not msg.get("tool_calls"):        # 拍 2：没有工具调用 -> 最终回答
            return msg.get("content") or ""

        for call in msg["tool_calls"]:       # 拍 3：连接器发真实的 HTTP 请求
            args = json.loads(call["function"]["arguments"] or "{}")
            print(f"[Agent] 点单：{call['function']['name']}({args})")
            result = tools[call["function"]["name"]](**args)
            print(f"[Agent] 收到：{result}")
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result, ensure_ascii=False)})

    return "(已达最大步数，强制停止)"
```

与第 2 章逐字对比：循环一个字没改。`tools[...]` 查到的从教学桩变成了真连接器——这就是连接器的全部意义：**循环不动，电线随插随用。**

### 第 5 步 · 入口：一个问题调工具，一个问题不调

入口准备两个问题：一个要翻用户自己的腾讯文档（模型应该调工具），一个纯知识（模型不应该调任何工具）——好观察「用不用工具」的判断到底从哪来：

```python
if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit("请先设置 OPENAI_BASE_URL（OpenAI 兼容地址，本地 Ollama 是 http://localhost:11434/v1）")
    if not TENCENT_DOCS_TOKEN:
        print("提示：没设 TENCENT_DOCS_TOKEN，本次用离线演示数据。\n")

    questions = [
        "帮我在腾讯文档里找找「三季度复盘」相关的资料，把标题和链接列出来。",
        "法国的首都是哪里？",
    ]
    for i, question in enumerate(questions, 1):
        print(f"问题 {i}：{question}")
        print(f"\nAgent：{run_agent(question, TOOLS, TOOL_SCHEMA)}\n")
```

第一个问题里有「腾讯文档」四个字，模型据此决定调工具；第二个问题里没有——模型直接回答。判断的依据，全在 schema 的那几句描述里。

以上七块代码按正文顺序放进一个文件（文件头补上 4 行 import 与 UTF-8 护栏），保存为 `ch11_connector.py`；配好 `OPENAI_BASE_URL`、`OPENAI_API_KEY`、`OCTOP_LEARN_MODEL` 三个环境变量，再执行 `python ch11_connector.py`。

想接真实腾讯文档，多配一个 `TENCENT_DOCS_TOKEN`：打开 <https://docs.qq.com/open/auth/mcp.html> 登录后复制页面上的 Token（就是 Octop 目录里那个「快速授权」按钮指向的地址）。不配也能跑，走离线演示数据；想换端点，改文件开头 `TENCENT_DOCS_MCP` 那一行就行。

（下面的输出是**没配 Token** 时的样子；配了 Token，同一条命令会打印 `[连接器] search_file('三季度复盘') -> N 条`，并把真实文档列出来。）

```text
提示：没设 TENCENT_DOCS_TOKEN，本次用离线演示数据。

问题 1：帮我在腾讯文档里找找「三季度复盘」相关的资料，把标题和链接列出来。
[Agent] 点单：search_my_docs({'keyword': '三季度复盘'})
[连接器] 未配置 TENCENT_DOCS_TOKEN，返回离线演示数据
[Agent] 收到：{'docs': [{'title': 'Q3 业务复盘（离线演示）', 'url': 'https://docs.qq.com/doc/DEMO_Q3'}, ...]}

Agent：在你腾讯文档里找到这些：
- Q3 业务复盘（离线演示）：https://docs.qq.com/doc/DEMO_Q3
- 周报模板 v2（离线演示）：https://docs.qq.com/doc/DEMO_WEEKLY

问题 2：法国的首都是哪里？

Agent：法国的首都是巴黎。
```

把这次运行画成图——建议先看图，再回头读代码：

![第 11 章典型运行：一根真电线，两种决策](../assets/ch11-typical-run.svg)

图上那条蓝色箭头只出现一次：模型调了一次工具就想清楚了；橙色那段全程没碰工具。**同一个 agent、同一份工具表，两种决策**——差别只在问题本身。

还嫌不过瘾？把工具换成 `create_smartcanvas_by_mdx`（从名字就能猜到：用 Markdown 新建一篇智能文档），问一句「把这段周报存进腾讯文档」——**循环仍然一行不用改**，只是工具表里换了一件更带劲的电器。

## 11.4 本章小结

- 连接器 = 外部 API 与模型之间的插线板：API + 说明书（schema）→ 包装成工具 → 注入工具表 → 模型按需调用真实 HTTP 接口。
- 模型从不直接碰网络：它输出意图，连接器发请求——「模型输出意图，代码执行意图」的第二幕。
- 描述写给模型看：选不选、参数对不对，几乎全由 schema 里那几句话决定。
- 失败要接得住：把超时、限流翻译成模型能读懂的一句话，而不是让异常炸掉循环。
- Octop 的形态：目录登记 30 种连接器（代码里定义八种认证方式，眼下用到五种），`remote` / `gateway` / `stdio` / `internal` 四种插头；builder 在 agent 启动时把实例翻成 MCP 服务配置（`种类__实例ID`），probe 先试灯再入库。
- 本章的例子用腾讯文档练手：它是 `remote` 插头的代表——服务方自带 MCP 端点，连接器只要拼好 URL、补一个 `Bearer` 头、走一遍 `initialize → tools/call`。换 API 只换适配函数，循环和说明书的写法一个字不改。

---

> **上一章**：[第 10 章 · 通道：接入 IM](ch10-channels.md)
> **下一章**：[第 12 章 · 自动化：定时任务与主动关怀](ch12-automation-cron.md)
