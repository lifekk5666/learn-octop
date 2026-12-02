# 第 4 章 · 专家 Experts

> **本章 motto：同一个模型，换一顶帽子就是一位新专家。**

![第 4 章主图：一个模型与两张 manifest 卡](../assets/ch04-experts.svg)

> **本章要解决的问题**：模型只有一颗「脑子」，它凭什么一会儿是营养师、一会儿是旅行博主？
> 读完本章你会明白：**专家不是另一个模型，而是一张 manifest 卡——名字、人设、工具、开场白，四样东西换出一位新专家。**
> 这张卡是 Octop 里可分享、可发布、可安装的最小单位，也是下一章「专家团」的成员名额。

---

## 4.1 场景引入：同一位演员，换一身行头

想象一位戏路极宽的演员。同一个他，今天进组演医生：

1. 剧本写着他的身份：「三甲医院内科主任医师，说话克制，只给量化建议。」
2. 道具组发给他听诊器和病历本。
3. 导演交代了上场第一句台词：「哪里不舒服？说症状，别说病名。」
4. 灯一亮，他「就是」那位医生了——没人看得出他昨天还演过厨子。

注意两件事：

- **人没换，换的是行头**：剧本（人设）、道具（工具）、开场台词（开场白）。
- **演什么，开演前就定了**：身份是预先写好的，没人能在他演到一半时递小抄改人设。

LLM 就是这位演员。给它不同的「行头」，它就是不同的专家——

![第 4 章概念图：同一个模型，两顶帽子](../assets/ch04-hats.svg)

工程上，这张「行头清单」有个名字：**manifest（清单）**。专家不是另一个模型，而是同一模型的另一份配置。

## 4.2 概念详解：一张 manifest 卡，四样东西换出一位专家

**卡上只有四样东西：**

| 字段 | 作用 | 类比 |
|---|---|---|
| 名字 | 展示给用户的身份与简介 | 剧本里的角色名 |
| 人设 prompt | 这位专家「怎么说话、怎么决策」的行为准则 | 剧本正文 |
| 工具 | 这位专家被授权的「手」 | 道具组发的道具 |
| 开场白 | 会话打开时的第一句话与快捷提问卡 | 上场第一句台词 |

在 Octop 的模板库里，这张卡是一个真实的 JSON 文件。下面是一张营养师卡的节选（示意，写法取自内置专家）：

```json
{
  "id": "nutritionist",
  "label": {"zh": "营养师", "en": "Nutritionist"},
  "description": {"zh": "只给量化建议的严谨营养师，先查数据再下结论。"},
  "welcome_message": {"zh": "告诉我你的身高、体重与饮食目标"},
  "prompt_files": ["SOUL.md"],
  "quick_prompts": [
    {"title": {"zh": "今晚吃什么"}, "prompt": {"zh": "帮我设计一份低油晚餐："}}
  ]
}
```

**逐个字段拆开看**（对照上面的四要素表，工具是唯一不在卡上的要素）：

| 字段 | 含义 | 对应要素 |
|---|---|---|
| `id` | 专家的唯一代号（也就是模板库里的目录名）。创建实例、API 引用、市场发布都用它指名道姓；**不参与界面展示** | —— |
| `label` | 展示名，`zh` / `en` 双语对象——专家列表里用户看到的卡片标题 | 名字 |
| `description` | 一句话简介，展示在专家卡上帮用户挑选；发布到市场时它就是货架文案 | 名字 |
| `welcome_message` | 开场白：新建会话时界面上展示的第一句话，同样支持双语 | 开场白 |
| `prompt_files` | 人设文档清单（相对模板目录的路径）。实例化时这些文件被「播种」进 agent 的工作区——`SOUL.md` 是内置专家的惯例名，内容才是真正的行为准则 | 人设 prompt |
| `quick_prompts` | 快捷提问卡：`title` 是界面上可点击的按钮文案，`prompt` 是点击后实际发给模型的问题——「今晚吃什么」这个按钮，发出去的是完整那句低油晚餐请求 | 开场白 |

读这张卡的小窍门：`zh` / `en` 成对出现是 manifest 的统一约定——凡是「说给用户听的」字段都带双语包装；而 `id` 和 `prompt_files` 是「说给系统听的」，所以是纯字符串 / 路径。

两个容易忽略的细节：**人设正文不写在卡里**，而写在 `prompt_files` 指向的文档里（内置专家常用 `SOUL.md`、`IDENTITY.md` 这样的文件名），实例化时被种进 agent 的工作区；**工具也不在卡上逐个罗列**，而是在创建时挂载——技能包、MCP 服务、知识库，都是「手」的来源。

**从卡到对话，只有三步，外加一条「出圈」的路：**

![第 4 章生命周期：从卡到对话的三步，与一条「出圈」的路](../assets/ch04-lifecycle.svg)

读图：①→②→③ 是每位用户每天都在走的路；④→市场→安装，是专家「出圈」的路。安装拿到的是同一张卡，走的还是 ②③——**发布不是另起炉灶，而是把实例化的流程交给下一个人。**

这正是专家的完整生命周期：**定义 → 实例化 → 运行 → 发布 → 市场 → 安装**。发布导出的是「可播种」的部分——人设文档、技能、开场白；会话记录、上传文件、密钥这类运行时数据会被明确排除。卡上干净，别人装上也干净。

### Octop 把「换帽子」工程化成了一条流水线

![第 4 章工程化流水线：模板库 → 专家目录 → 创建管道 → 发布与市场](../assets/ch04-pipeline.svg)

- **专家目录**：服务启动时扫描模板库，把每个带 manifest 的目录装订成一张「卡」，供界面上的专家列表展示。
- **创建管道**：从卡到 agent 的组装线——解析 manifest、生成创建规格、把人设文档与技能种进工作区，再把用户在创建面板上勾选的内容作为补丁叠加进去（Composer 就是干这个的）。
- **发布与市场**：发布把工作区导出成带唯一代号的快照；市场侧把远端技能包归一成同样的「卡 + 人设 + 技能」形态，甚至用一次额外的 LLM 调用生成欢迎语和快捷卡——生成结果仍要过字数、图标、配色三道护栏。

无论哪一环，专家始终只是**同一模型的另一份配置**——没有新模型，只有新帽子。

### 专家的房间：工作区长什么样

新建一位专家，Octop 会给它开一间**独立的房间**——电脑上的一个目录。房间里东西不多，但每样都有固定位置：

| 房间里的东西 | 是什么 | 什么时候用 |
|---|---|---|
| `AGENTS.md` | 工作说明：这位专家怎么做事、哪些操作要先问 | 每次对话都读 |
| `USER.md` | 关于你的长期档案（称呼、偏好） | 每次对话都读 |
| `MEMORY.md` | 强记忆：每次进场必读的约定 | 每次对话都读 |
| `BOOTSTRAP.md` | 第一次进房的引导仪式 | 首次对话 |
| `PROACTIVE.md` | 主动联系用户时的行为规矩 | 主动关怀时（第 12 章） |
| `skills/` | 技能柜：一门手艺一个文件夹（内含 `SKILL.md`） | 装上就会（第 7 章） |
| `agents/` | 子智能体名单：每个 `.md` 是一位可临时派工的帮手 | 需要外包时（第 6 章） |
| `sessions/` | 会话流水账（`.jsonl`，一行一条消息） | 每轮落盘（第 3 章） |
| `checkpoints.sqlite` + 记忆库 | 现场快照与长期记忆的抽屉 | 续聊、续命、回忆（第 3、9 章） |
| `.octop/manifest.json` | 门牌：开场白与快捷提问卡，从模板库拷来 | 打开会话时展示 |
| `output/` | 成品区：导出的文件放这里 | 任务完成后 |

这间房不是空模板——新建时它会被**播种**，之后这位专家的所有对话、记忆、产物都住在这里。备份这间房，就等于备份这位专家。

### 新建专家：五步把一张卡变成一间房

1. **填创建面板**：选一张模板卡、勾上要挂的知识库 / MCP / 技能、取个名字，提交（`POST /api/agents`）。
2. **分身份与房间**：后台给专家分配 `agent_id` 和工作区目录（受用户配额与目录策略约束）。
3. **种模板**：把模板库（`library/<id>/`）里的人设文件、`manifest.json` 拷进房间——门牌落在 `.octop/manifest.json`。
4. **初始化房间**：harness 播种 `AGENTS.md` / `USER.md` / `MEMORY.md` 等基础文件，拷入内置技能与内置子智能体，建好 `sessions/`、存档和记忆库。
5. **启动上架**：专家挂到运行时、登记定时关怀，控制台专家列表里出现它的卡片。任何一步失败都会回滚，不会留下半间房。

### 使用专家：六步走完一段对话

1. **消息进门**：网页控制台或 IM 通道送来一句话。
2. **认人认房**：拼出四段 `session_key`（第 3 章）→ 查登记簿 → 复用旧房或开新房。
3. **拼当轮原料**：按专家的配置挂上知识库检索、MCP 连接器、技能——「手」在这一步装上。
4. **开循环**：原生专家在 Octop 进程里跑第 2 章的循环；托管专家把活交给 ACP 子进程。
5. **边说边记账**：回复边生成边推给界面；消息落进流水账，用量记进账本。
6. **送达**：控制台里边生成边显示；IM 通道经 gateway 适配器发回群聊或私聊。

![第 4 章专家的房间与两条流程：工作区、新建、使用](../assets/ch04-workspace-and-flows.svg)

读图：上半是房间的平面图——文件各就各位；中间是新建的五步；下半是使用时的六步。**房间是容器，模板是种子，登记簿是路条：专家的一生就住在这三样东西里。**

## 4.3 可运行示例：两顶帽子，同一个问题

完整文件 152 行，纯标准库、无第三方依赖（文件头的 import、UTF-8 护栏与 `MAX_STEPS` 在正文中省略，自己拼文件时补上即可）。本节把它拆成六步——每步先说清「这一步在干什么」，再贴对应的代码；文末附一次典型运行。

### 第 1 步 · 一张 manifest 卡

卡上四要素：名字 / 人设 prompt / 工具（名字列表）/ 开场白。真实 Octop 里这张卡叫 manifest.json，人设正文写在 SOUL.md 等文档里随卡播种：

```python
NUTRITIONIST = {
    "name": "小蔬",
    "role": "严谨的营养师",
    "persona": "你是一位严谨的营养师。说话克制、只给量化建议；涉及具体菜肴先查热量再下结论。",
    "tools": ["lookup_calorie"],
    "greeting": "你好，我是小蔬。告诉我你的身高、体重与饮食目标，我会给出可执行的数字。",
}

TRAVELER = {
    "name": "阿飞",
    "role": "幽默的旅行博主",
    "persona": "你是一位走遍 40 个国家的幽默旅行博主。爱讲段子，任何问题都能绕到旅行上。",
    "tools": [],  # 纯聊，不带工具
    "greeting": "哈喽！我是阿飞，一个用胃丈量世界的男人。今天想去哪儿浪？",
}
```

两张卡唯一的结构差异在 `tools`：营养师挂了一个热量查询工具，博主两手空空。这一点点差异，最后会变成输出里看得见的鸿沟。

### 第 2 步 · 工具箱：卡上写名字，从这里领取「手」

工具箱按名字提供真正的「手」：`table.get(dish, 250)` 是字典取值的安全写法——查到给对应值，查不到就用默认的 250。工具说明书从「全局一份」变成「按名字领取」，每位专家只拿到自己卡上勾选的那些。

```python
def lookup_calorie(dish):
    """查询一道常见菜的大致热量（千卡）。"""
    table = {"米饭": 130, "西兰花": 34, "蔬菜沙拉": 120, "红烧肉": 475, "麻辣火锅": 550}
    return {"dish": dish, "kcal": table.get(dish, 250)}


TOOLS = {"lookup_calorie": lookup_calorie}

# 工具说明书：告诉模型有哪些「手」可以用（OpenAI function calling 格式）
TOOL_SCHEMAS = {
    "lookup_calorie": {
        "type": "function",
        "function": {
            "name": "lookup_calorie",
            "description": "查询一道常见菜的大致热量（千卡）",
            "parameters": {
                "type": "object",
                "properties": {"dish": {"type": "string"}},
                "required": ["dish"],
            },
        },
    }
}
```

和第 2 章唯一的区别：工具说明书从「全局一份」变成了「按名字领取」——每位专家只拿到自己卡上勾选的那些。

### 第 3 步 · 模型入口 chat()：tools 由卡决定

还是第 2 章那个「原样交还」的入口，只加了一个可选参数 `tools`：卡上挂了工具，才把工具说明书塞进请求体；没挂，请求里连这个字段都没有。

```python
def chat(messages: list[dict], tools=None) -> dict:
    """把 messages 发给模型，返回的助手消息原样交还。没挂工具的专家不带 tools 字段。"""
    body = {
        "model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
        "messages": messages,
    }
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]
```

还是第 2 章那个「原样交还」的入口，只加了一个可选参数：请求里带不带 `tools`，由专家的卡说了算。没挂工具的博主，请求里干脆没有这个字段——模型连「动手」的念头都不会有。

### 第 4 步 · make_expert 工厂：把卡实例化

工厂把一张卡实例化成可用对象：拼 system prompt、配工具表、带开场白。`TOOLS[n].__doc__` 取的是函数自己的说明书文本（就是 def 下面那行 docstring）；`manifest.get("tools", [])` 表示「没写 tools 就当空列表」。

```python
def make_expert(manifest):
    """组装 system prompt（人设 + 工具清单）、工具表与开场白。"""
    tool_names = manifest.get("tools", [])
    lines = []
    for n in tool_names:
        lines.append(f"- {n}：{TOOLS[n].__doc__.strip()}")
    tool_lines = "\n".join(lines)
    system = manifest["persona"]
    if tool_lines:
        system += "\n\n你可以使用以下工具，需要数据时先查再用：\n" + tool_lines
    else:
        system += "\n\n你没有工具，靠阅历与嘴皮子回答。"
    tools = {}
    for n in tool_names:
        tools[n] = TOOLS[n]
    return {
        "name": manifest["name"],
        "system": system,
        "greeting": manifest["greeting"],
        "tools": tools,
    }
```

工厂产出四样东西：拼好的 system prompt（人设 + 工具清单）、工具表、开场白、名字。注意 system prompt 的组装逻辑——**卡上写的是「有哪些工具」，种进 system 的还有一句「怎么用这些工具」的行为指令**。

### 第 5 步 · answer()：还是第 2 章的循环，多一条 system

还是第 2 章的循环，只在 `messages` 开头多了一条 `system` 人设。`schemas or None` 的意思是：有工具就传说明书，空列表就传 `None`。

```python
def answer(expert, question, max_steps=MAX_STEPS):
    """第 2 章的循环 + 一条 system：帽子戴上，循环照旧。"""
    messages = [
        {"role": "system", "content": expert["system"]},
        {"role": "user", "content": question},
    ]
    schemas = []
    for n in expert["tools"]:
        schemas.append(TOOL_SCHEMAS[n])
    for step in range(1, max_steps + 1):
        msg = chat(messages, tools=schemas or None)
        messages.append(msg)               # 助手消息原样进历史
        if not msg.get("tool_calls"):      # 专家不动手了 = 回答完成
            return msg.get("content") or ""
        for call in msg["tool_calls"]:
            name = call["function"]["name"]
            args = json.loads(call["function"]["arguments"] or "{}")
            result = expert["tools"][name](**args)
            print(f"  [第{step}步] {expert['name']} 调用 {name}({args}) -> {result}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )
    return "(已达最大步数，强制停止)"
```

和第 2 章 `run_agent` 并排看：循环一个字都没变，唯一的变化是 `messages` 开头多了一条 `system` 人设。**所谓专家，就是「第 2 章的循环 + 一条不同的 system + 一张不同的工具表」。**

### 第 6 步 · 入口：两顶帽子，同一个问题

入口把两张卡都实例化，用同一个问题各问一遍——帽子一换，连「用不用工具」都不一样了。

```python
if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )

    question = "晚饭吃一顿麻辣火锅怎么样？"
    print(f"同一个模型，两顶帽子。问题：「{question}」\n")

    for manifest in (NUTRITIONIST, TRAVELER):
        expert = make_expert(manifest)
        print(f"=== 专家 {expert['name']} · {manifest['role']} ===")
        print(f"开场白：{expert['greeting']}")
        print(f"用户：{question}")
        print(f"{expert['name']}：{answer(expert, question)}\n")
```

以上六块按正文顺序放进一个文件（文件头补上 import、UTF-8 护栏与 `MAX_STEPS`）、保存为 `ch04_expert.py`；配好 `OPENAI_BASE_URL`（OpenAI 兼容接口地址，本地 Ollama 为 `http://localhost:11434/v1`）、`OPENAI_API_KEY`（可随便填）、`OCTOP_LEARN_MODEL`（模型名）三个环境变量，再执行 `python ch04_expert.py` 即可运行。

（措辞取决于模型，差别来自「帽子」）

```text
同一个模型，两顶帽子。问题：「晚饭吃一顿麻辣火锅怎么样？」

=== 专家 小蔬 · 严谨的营养师 ===
开场白：你好，我是小蔬。告诉我你的身高、体重与饮食目标，我会给出可执行的数字。
用户：晚饭吃一顿麻辣火锅怎么样？
  [第1步] 小蔬 调用 lookup_calorie({'dish': '麻辣火锅'})
  [第1步] 工具返回 {'dish': '麻辣火锅', 'kcal': 550}
小蔬：一顿麻辣火锅约 550 千卡起，加上蘸料和饮品常超过 800 千卡，钠含量也偏高。
建议搭配清汤锅底并控制频次。如需个体化方案，请咨询专业医师。

=== 专家 阿飞 · 幽默的旅行博主 ===
开场白：哈喽！我是阿飞，一个用胃丈量世界的男人。今天想去哪儿浪？
用户：晚饭吃一顿麻辣火锅怎么样？
阿飞：这还用问？火锅不是晚饭，是一场小型旅行——锅一开，你就已经坐在嘉陵江边了。
所以换个问法：下一站，想不想去重庆涮一顿原版的？
```

把这次运行画成图——建议先看图，再回头读代码：

![第 4 章典型运行轨迹：同一个问题，两顶帽子](../assets/ch04-typical-run.svg)

观察输出：同一个模型、同一个问题，帽子一换，连「用不用工具」都不一样了——营养师先查热量再说话，博主直接开聊。这正是「专家 = 人设 + 工具 + 开场白」的缩影。

## 4.4 本章小结

- 专家不是新模型，而是一张 manifest 卡：名字、人设 prompt、工具、开场白。
- 实例化 = 把卡上的内容种进一个 agent 的工作区；对话运行 = 第 2 章的循环披上这层人设。
- 专家有一间独立房间：`AGENTS.md` 工作说明、`USER.md` / `MEMORY.md` 长期档案、`skills/` 与 `agents/` 抽屉、`sessions/` 流水账与存档、`.octop/manifest.json` 门牌；新建时从模板库播种，使用时按 `session_key` 认房、挂原料、开循环。
- 人设正文写在 `SOUL.md` 这类文档里随卡播种；工具是创建时挂载的「手」；开场白定下第一印象。
- 完整生命周期：定义 → 实例化 → 运行 → 发布 → 市场 → 安装；发布带走人设与技能，不带走会话与密钥。
- 一顶帽子是专家，一群专家互相委派就是下一章的主题：专家团 Teams。

---

> **上一章**：[第 3 章 · 会话与多用户](ch03-sessions-and-threads.md)
> **下一章**：[第 5 章 · 专家团 Teams](ch05-expert-teams.md)
