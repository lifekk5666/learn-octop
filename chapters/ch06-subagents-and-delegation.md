# 第 6 章 · 子智能体与委派

> **本章 motto：把子任务交给一间空屋子，主屋保持整洁。**

![第 6 章主图：任务纸条递进空屋子，只把结论搬回主屋](../assets/ch06-subagents-and-delegation.svg)

> **本章要解决的问题**：一个 agent 什么都自己干，上下文很快被中间过程塞满——查过的资料、试错的记录、几十次工具输出。
> 读完本章你会明白：**解决拥挤的办法不是换更大的房子，而是委派——把子任务连人带历史搬进一间空屋子，只把结论搬回主屋。**
> 第 5 章的专家团让多位专家互相认识；本章讲清他们之间传递的到底是什么——一张纸条，和一整间空屋子。

---

## 6.1 场景引入：刷墙工与验收单

想象你住在一间收拾得整洁的公寓里，某天要做全屋刷墙。刷墙是件脏活：粉尘、噪音、废料，一样都不少。你在客厅里直接刷，家具全毁、地板报废——房子是刷好了，日子没法过了。

正确的做法人人都懂：**把施工搬进另一间空屋子。**

1. 你写一张「施工任务单」：刷哪面墙、用什么颜色、什么时候完工。
2. 工人拿着任务单进场。他们看不到你客厅里的任何东西——你的家具、你的日程、你上周末的购物清单，统统不在场。
3. 空屋里发生的一切都留在空屋里：调色失败三次、滚筒换了两个、地上铺满报纸。
4. 完工后，工人只递回一张「验收单」。你的客厅自始至终只多了这一张纸。

注意两件事：

- **工人拿到的只有任务单**。他们不继承你客厅里的任何上下文——这不是失礼，而是设计：不带偏见进场，不带杂物离场。
- **中间过程不过夜**。空屋里翻过多少次车，你一概不知也无需知晓——你只为结果买单。

主 agent 的上下文（`messages[]`）就是那间客厅；子 agent 就是那间空屋子。委派，就是这对关系的全部：

![第 6 章客厅与空屋子：一张纸条进，一张纸条出](../assets/ch06-two-rooms.svg)

在 AI 工程里，这个模式叫**上下文隔离**：主屋只保留结论与决策，杂物全部外包。

## 6.2 概念详解：委派的「五步」与上下文隔离

委派不是把整个对话复制一份扔过去，而是一次有严格纪律的交接。全过程固定五步：

![第 6 章委派五步时序：全新 messages[] 从零开始](../assets/ch06-isolation-seq.svg)

读图：第 3 步是整个机制的灵魂——子 agent 的 `messages[]` 是**全新的一份**，与主 agent 的历史零共享。两个 agent 之间唯一的通道，就是「任务纸条进、结论纸条出」。

**支撑这次交接的只有三个数据结构：**

| 结构 | 角色 | 类比 |
|---|---|---|
| 任务描述（message） | 主 agent 唯一递进空屋子的东西 | 施工任务单 |
| 独立的 `messages[]` | 子 agent 的全部记忆，从零开始 | 空屋子 |
| 返回的结论文本 | 唯一搬回主屋的东西，作为一次工具结果 | 验收单 |

**一条铁律**：主 agent 不代替子 agent 回答。委派之后，主屋要做的只有等待——把问题原样递进去，把结论原样搬回来。Octop 在委派工具的说明里把这句话写进了提示词：「调用 ask_agent……不要代替对方回答」，因为抢答会污染隔离：子 agent 的专业判断被主屋的预设立场覆盖，空屋子就白开了。

**为什么值得隔离？三个理由，一个比一个硬：**

- 上下文窗口是稀缺资源：主 agent 装得下的「有价值的纸」有限，中间过程是最先该清走的东西。
- 中间过程又臭又长：一次调研可能伴随几十次工具调用，原始输出动辄上万字——主 agent 只需要要点。
- 隔离同时是边界：不同的空屋子可以挂不同的角色设定与权限，一间屋子干一件事，互不串台。

### Octop 把委派工程化成了三个通道

上面的原理在生产环境里长成了三条通道，主 agent 按需选择：

![第 6 章三条委派通道：目录 · 本地子智能体 · 回环 MCP](../assets/ch06-channels.svg)

**通道一 · 子智能体目录（Catalog）**：Octop 内置了一座「人才库」——数百份 markdown 写成的岗位说明书，frontmatter 记名字与一句话职责，正文写身份、使命、必须遵守的规则；按语种（中/英）和工种（工程、设计、金融、营销……）分目录存放，服务启动时扫描进内存目录，每个子智能体以文件名衍生出稳定 slug。挑人，就是从这个目录里挑一份说明书。开屋的「门」也有真名：智能体运行时 octop-harness 建在开源框架 deepagents 之上，它暴露的派工工具字面就叫 **`task`**——说明书原文是「Launch an ephemeral subagent to handle a complex, multi-step task」，参数正是 `description`（任务说明书）与 `subagent_type`（岗位名）；安装进工作区 `agents/` 目录的说明书，会被装订成 `task` 可点名的岗位。

**通道二 · 托管 runner 的本地子智能体**：托管专家的 runner 在自己的项目目录里养自己的子智能体（Octop 为各家 runner 约定了统一的 `agents` 子目录）。用户在消息里写 `@名字`，Octop 就往提示里注入一张「委派便签」——「用户点名了子智能体 X。把这件事交给同名子智能体。」——委派本身由 runner 在自己的世界里完成。

**通道三 · 回环 MCP：ask_agent**：当要找的不是本地子智能体、而是同一位用户团队里的另一位专家时，Octop 把「专家委派」包装成与知识库同款的回环 MCP 工具（第 2 章见过的六件回环工具之一）。它提供两件工具：`agent_list`（能找谁）与 `ask_agent`（问谁、问什么）；调用凭证里封着「哪个用户、从哪个专家、哪条会话」的范围信息，对方专家在自己的进程里独立作答，Octop 只把「对方名字 + 最终回答」这一行文本回传给主 agent。

三条通道并排看，差别只在「屋里坐的是谁」：

| 通道 | 屋里坐的是谁 | 谁来开门 | 干完之后 |
|---|---|---|---|
| 一 · 子智能体目录 | 从一份岗位说明书**即席实例化**的临时帮手 | 主 agent 需要时开屋 | 屋子随即清空，只留结论 |
| 二 · runner 的本地子智能体 | runner 项目目录里的子智能体（`@名字` 点名） | 托管 runner 在自己的世界里 | 归 runner 自己的机制管理 |
| 三 · 回环 MCP ask_agent | 同一用户团队里的另一位**正式专家** | Octop 包装成的回环工具 | 专家继续健在——工作区、工具、记忆都还在 |

无论哪条通道，拆开包装都是同一件事：**一间空屋子，一张纸条进，一张纸条出。**机制完全共享，本章演示选通道一的形态——子智能体最纯粹：没有工作区、没有工具、用完即弃，屋里除了隔离什么都没有；等哪天屋里坐上正式专家（通道三），同一套五步一个字都不用改。

## 6.3 可运行示例：两个空屋子的隔离实验

完整文件 149 行，纯标准库、无第三方依赖（文件头的 import、UTF-8 护栏与 `REFINE_PROMPT` 在正文中省略，自己拼文件时补上即可）。它把主 agent 接成一位「只委派、不动手」的项目经理——为「周末骑行」写一段公众号文案：调研和写作两件脏活，分别外派给两位子 agent。本节把它拆成七步——每步先说清「这一步在干什么」，再贴对应的代码；文末附一次典型运行。

### 第 1 步 · 岗位说明书：主屋与空屋各有一份

先看两间空屋子各拿到的岗位说明书，以及主 agent 自己的说明书——分工边界就写在这里。

```python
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
```

两份空屋子的岗位说明书写死了分工边界：调研员不写文案、文案手不寒暄。`DEFAULT_PLAN` 是拆解失败时的兜底——LLM 的 JSON 输出偶尔不合法，工程上永远留一条能跑通的路。

### 第 2 步 · 模型入口与上下文账本

`chat()` 与第 2 章逐行相同（本章连 `tools` 参数都不需要）；`show()` 是本章特有的「账本」：打印当前 `messages` 的条数和总字数。

```python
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
```

`chat()` 与第 2 章逐行相同（本章连 `tools` 参数都不需要）。`show()` 是本章特有的「账本」：每一步打印当前 `messages[]` 的条数与总字数——隔离是不是真的，最后用数字对账。

### 第 3 步 · 空屋子 run_sub_agent：全新 messages[]，零共享

空屋子从零创建 `messages`：一条岗位说明书、一张任务纸条；几轮打磨后只交回最后结论，全程上下文都留在这个函数里。

```python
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
```

隔离的铁律在这一行成立——`messages` 在函数体内部**从零创建**，主屋的历史根本不在作用域里，想带也带不进来。函数返回值只有 `answer` 一张验收单；每轮打印的账本会告诉你屋里长到了多少字，而那些字永远不出屋。

### 第 4 步 · 委派工具 task：纸条进，结论出

`task` 是空屋子的门，与真实 harness 同名同形——说明书和岗位名进，一行结论出。

```python
def task(description, subagent_type) -> str:
    """空屋子的门：与真实 harness 同名同形——说明书 + 岗位名进，一行结论出。"""
    print(f"[task] 把任务说明书递给 {subagent_type}（{len(description)} 字，不带主上下文）")
    answer = run_sub_agent(subagent_type, description)
    print(f"[task] {subagent_type} 只回传结论 {len(answer)} 字；空屋子随即清空")
    return f"{subagent_type}: {answer}"  # 主上下文里只多这一行
```

先说清屋里坐的是谁：`run_sub_agent` 从岗位说明书里**即席实例化**出「调研员」「文案手」——没有工作区、没有工具、用完即弃，这是通道一的子智能体，不是带全套家当的正式专家；它才是本章的教学替身。而 `task` 不是替身——**真实 harness 里这个工具就叫这个名字**：octop-harness 建在 deepagents 之上，派工工具的签名正是 `task(description, subagent_type)`，与本章逐字相同。通道二归 runner 内部机制，唯一另一个以工具形态暴露的委派是通道三的 `agent_list` / `ask_agent`（委派对象是正式专家）。三条通道的出口长得一模一样：**说明书进，一行文本出**。主上下文里留下的只有 `f"{subagent_type}: {answer}"` 这一行，生产环境里它就是作为一次工具结果回流进主 agent 的 `messages[]` 的。

### 第 5 步 · 拆解 decompose：主 agent 只拍的第一拍

主 agent 的第一拍：让模型把总任务拆成两个子任务。`re.search` 截出 `{...}` 那段 JSON，`try/except` 兜住解析失败，最后用 `DEFAULT_PLAN` 把缺的字段补齐。

```python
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
```

主 agent 的第一拍：让模型自己决定「调研什么、写什么」。解析用「正则截 `{...}` + try/except + 兜底」三板斧——模型的 JSON 不合法时程序照样能跑，这是教程代码里唯一的容错，也是生产里拆解环节的常态。

### 第 6 步 · 主流程 main：三拍收尾

主流程三拍：拆解 → 依次委派（第二张纸条捎上第一间屋的结论）→ 汇总。`split(': ', 1)[-1]` 是按第一个冒号切开、取后半段，把结论前面的「岗位名: 」前缀去掉。

```python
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
```

三拍：拆解 → 依次委派（第二张纸条里捎上第一间屋的结论——这是主屋里唯一一次「信息搬运」）→ 汇总。注意最后的 `final_messages`：主屋的全部记忆就是两行结论，中间过程一页都没有。生产环境里，委派的调用由第 2 章那个循环里的 `tool_calls` 触发；这里为了聚焦隔离，直接以函数调用呈现。

### 第 7 步 · 入口

入口只在直接运行本文件时执行：验环境，然后调 `main()`。

```python
if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )
    main()
```

以上七块按正文顺序放进一个文件（文件头补上 import、UTF-8 护栏与 `REFINE_PROMPT`）、保存为 `ch06_delegation.py`；配好 `OPENAI_BASE_URL`（OpenAI 兼容接口地址，本地 Ollama 为 `http://localhost:11434/v1`）、`OPENAI_API_KEY`（可随便填）、`OCTOP_LEARN_MODEL`（模型名）三个环境变量，再执行 `python ch06_delegation.py` 即可运行。

（上下文字数取决于模型自己的输出长度）

```text
用户：为「周末骑行」写一段公众号文案
（https://api.example.com/v1）

[主 agent] 拆解完成：调研要点 + 扩写文案
  [主 agent 拆解后] 上下文 3 条 / 152 字

[task] 把任务说明书递给 调研员（38 字，不带主上下文）
  [子·调研员 第1步] 上下文 3 条 / 271 字
  [子·调研员 第2步] 上下文 5 条 / 498 字
[task] 调研员 只回传结论 126 字；空屋子随即清空

[task] 把任务说明书递给 文案手（201 字，含调研员结论）
  [子·文案手 第1步] 上下文 3 条 / 486 字
  [子·文案手 第2步] 上下文 5 条 / 931 字
[task] 文案手 只回传结论 118 字；空屋子随即清空

  [主 agent 汇总] 上下文 5 条 / 384 字

主 agent：周末清晨，骑向城市边缘……
```

看账本就知道隔离是真的：两位子 agent 的上下文各自长到几百字，回到主屋的只有两行结论——**126 字和 118 字**。

把这次运行画成图——建议先看图，再回头读代码：

![第 6 章典型运行轨迹：用数字证明隔离是真的](../assets/ch06-typical-run.svg)

试试把 `rounds` 调成 3，观察子 agent 的上下文在自己的屋里继续生长，而主屋的账本纹丝不动——隔离不靠自觉，靠的是「每间屋子一份全新 `messages[]`」这个结构事实。

## 6.4 本章小结

- 委派固定五步：拆解 → 递纸条（`task`）→ 空屋子从零开跑 → 只回结论 → 汇总。
- 隔离的核心是一条双向纪律：子 agent 拿到的只有任务描述，主 agent 收到的只有结论文本。
- 通道只有一条：结论作为一次工具结果回到主上下文，中间过程全部留在空屋里。
- Octop 把它工程化为三个通道：内置子智能体目录（派工工具就叫 `task`）、托管 runner 的本地子智能体（`@名字` + 委派便签）、跨专家的回环 MCP `ask_agent`（带范围凭证）。
- 会委派的 agent 才装得下大任务：主屋只留结论与决策，杂活全部外包。

---

> **上一章**：[第 5 章 · 专家团 Teams](ch05-expert-teams.md)
> **下一章**：[第 7 章 · 技能与插件](ch07-skills-and-plugins.md)
