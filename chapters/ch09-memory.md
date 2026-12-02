# 第 9 章 · 记忆

> **本章 motto：聊天记录是流水账，记忆是提炼后的人生。**

![第 9 章主图：两轮对话，提炼入库，召回注入](../assets/ch09-memory.svg)

> **本章要解决的问题**：模型自己没有任何记性——每个新会话开始，它都不认识你。
> 读完本章你会明白：**「记得你」的从来不是模型，而是一套「提炼 + 召回」的系统**——
> 对话静默或结束后把值得记的事实存下来，之后每次新的提问再把相关的记忆送到模型眼前。

---

## 9.1 场景引入：老朋友的记性

想象两家楼下咖啡店。你在 A 店说过十次「少糖」，第十一次店员照样问：「要加糖吗？」——他不是不想记住，而是根本不记得之前发生过什么：每次接待你，对他都是第一次。B 店不一样：第二次你进门，少糖的咖啡已经放在台面上，老板还顺口问一句：「今天还是燕麦奶？」

![第 9 章两家咖啡店：A 店每次都是第一次，B 店有小本本](../assets/ch09-two-rounds.svg)

老板不是过目不忘的天才。他只是收摊后有个习惯：把当天对话里重要的事拣出来记进小本本——「常客王先生：咖啡少糖，常换燕麦奶」；第二天开门前，翻一眼。注意两点：小本本上记的不是对话原文，而是提炼出的事实——「今天天气不错所以来杯咖啡」不会上榜，「少糖」会上榜；让老板「记得你」的不是脑子，是流程——收摊后提炼、开门前翻一眼，少了任何一步，小本本就只是废纸。

LLM 就是 A 店店员：每个新会话开始，它的上下文都是一张白纸，你说过什么它一无所知。聊天记录（`messages[]`）是流水账——会话一关，再没有人回头看它；而记忆，是从流水账里提炼出的人生。第 1 轮里模型那句「已经记住了」其实是空话——它什么都没存下来；真正完成「记住」动作的是这套系统，正是本章要造的东西。

## 9.2 概念详解：先记住，再想起

记忆系统只回答两个问题：**什么值得记住？什么时候想起来？** 前者发生在对话结束（或静默）后，后者发生在**每次新的用户提问时**——不限于新会话。

![第 9 章记忆的六拍：记住在对话结束后，想起在每次新提问时](../assets/ch09-pipeline.svg)

读图：整条链上真正的「智能时刻」只有两处——第 3 拍用 LLM 提炼、第 5 拍靠检索挑选，其余都是普通的存与查。模型自始至终什么都没记住：它记得你，是因为第 6 拍有人把记忆递到了它眼前。

**教学版只留三层「记忆账本」，名字照搬真实源码**（真实系统还有实体 Entity、实体页 EntityPage、别名表 Alias 等，教学版不展开）：

| 结构 | 角色 | 真实源码 | 类比 |
|---|---|---|---|
| 流水账 | 提炼的原材料：每轮的用户输入与最终回复原样落库，插入后不改 | RawEvent | 老板的小票存根 |
| 候选记忆 | 提炼出的事实，带分类、重要度和置信度，转正前不生效 | Candidate | 打好的草稿 |
| 记忆条目 | 转正后的正式事实，长期保存 | AtomCard | 小本本上的一行字 |

**候选记忆长什么样：** 不是把聊天记录复制一份，而是五类结构化事实——

- **Fact**：用户对海鲜过敏。
- **Preference**：回答尽量简短，先给结论。
- **Decision**：项目先做 Augment 模式，不做 Replace。
- **Task**：下周三要交季度报告。
- **ConflictCandidate**：新说法和旧记忆打架（例如「改做 Replace 了」遇上「先做 Augment」），标成冲突候选，等人裁决。

每条还带重要度（low / medium / high）、置信度（low / medium / high）、原文引用 `verbatim_quote` 和来源事件 id；而且**重要度为 high 时，提炼句必须和原文逐字一致**，不许改写。特别有一条铁律——**防稀释**：提炼时否定词必须原样保留。「我决定不做 Replace」被提炼成「项目做 Replace」，等于记下一条相反的记忆，比不记还糟。

**一次记忆的一生（参考实例）：**

| 阶段 | 存成什么 | 例子 |
|---|---|---|
| L0 流水账 | RawEvent：原话、时间、事件类型，落库后不改 | 用户：我对海鲜过敏，平时喜欢爬山 |
| L1 候选 | Candidate：一条事实 + 类型 / 重要度 / 置信度 + 原文引用 | Preference · 重要度 high · 置信度 high ·「用户对海鲜过敏」 |
| 转正检查 | 默认通过；低置信 + 低重要丢；重复就合并；冲突进人工 | 通过 → 落成原子 |
| L2 记忆条目 | AtomCard：正式事实，挂在「User」这个实体下，保留来源引用 | 「用户对海鲜过敏」 |
| 召回 | 按问题检索、重排、限量注入 | 问「推荐家餐厅」→ 因重要度高被注入 |

**两道护栏**（没有它们，记忆系统会烧钱且失控）：

- **触发时机**：这两件事的节奏完全不同。流水账每轮就落：一轮模型调用结束后，后台线程把这轮的用户话和最终回复存成 RawEvent，不阻塞回复；中间的思考、工具调用与工具结果不进记忆（要完整流水另有 JSONL 日志）。提炼则要等：默认会话静默 5 分钟后触发（每来一个新回合，计时器就往后推 5 分钟），也可以配成每 6 小时扫一遍，或由宿主在会话真正结束时显式触发；关掉自动提炼时，只剩显式触发这一条路。
- **注入预算**：召回的记忆按相关度排序、限量注入：每条截断、同一实体最多几条、总量按 token 预算封顶——记忆库再大，prompt 也不能跟着爆炸。

**存储时间线（示意）**：09:00 用户发来一句话 → 09:00:01 这轮的用户话和最终回复进流水账（后台，不阻塞）→ 09:05 仍无新消息，空闲计时器触发提炼，候选转正成正式记忆 → 09:10 用户开新会话问「推荐家餐厅」，召回把这条记忆注入 system prompt。

### Octop 把记忆工程化成了 octop_memory 模块

上面的迷你流程是原理。Octop 把它做成一条独立于对话主循环的记忆管线，挂在每个专家身上（几个开关分别控制捕获、注入、提炼是否启用），四拍各只回答一个问题：

![第 9 章Octop 记忆管线：捕获 · 提炼 · 转正 · 召回](../assets/ch09-four-stages.svg)

- **怎么保证提炼错了能重来？**——**捕获**：每轮的用户输入和最终回复先原样落库（RawEvent，插入后不改），原材料永远都在；中间的思考、工具调用和工具结果不进记忆。
- **谁来判断什么值得记？**——**提炼**：独立的辅助 LLM（端点/模型在记忆服务的 `llm` 配置里单独指定，可以不是聊天用的那个）从流水账里产出「候选记忆」（Candidate）：分五类（Fact / Decision / Task / Preference / ConflictCandidate），带重要度、置信度和原文引用；候选先不直接生效。
- **候选什么时候算数？**——**转正**：默认放行（demotion-only），只拦两种例外——置信度和重要度都低（闲聊噪音）直接丢、和旧事实完全重复就合并；和旧事实直接矛盾则进「冲突 / 待人工」队列。转正后挂到稳定实体（User / Project 之类）上，并保留原文引用；被新事实替代的旧条目走「废弃」而不是删除，随时可追溯。
- **每次提问怎么想起？**——**召回**：触发时机很简单——**每条新的用户消息进来时查一次**；同一轮里模型来回调工具的中间步骤沿用这份结果，不重复查。默认只翻「原子事实」的全文索引（FTS5，可选再叠向量）：先按字面找出一批候选，再用五把尺子排序——贴不贴题（BM25 相关度 0.40）、重不重要（重要度 0.20）、可不可信（置信度 0.15）、新不新鲜（新近度 0.15）、来自哪一层（原子层优先，来源层级 0.10）；然后同一实体最多留几条、总长度按 token 预算截断，拼成一小段「记忆卡」贴在这条用户消息上。自动召回只翻原子；模型需要原始对话细节时，自己调 `memory_search` / `memory_get`（`memory_save` 是手动存），这时才放开跨层搜索。

举个示意：问「周末推荐个吃饭的地方？」——「用户对海鲜过敏」（命中相关词、重要度高）排前；「用户喜欢爬山」（只沾到「周末」、重要度中）排后；很久以前的一条同类偏好会被「新近度」再扣一点；同一实体已经占了两条名额时，后面的同类事实会被截掉。

存储层面一句带过：每个专家一个独立的记忆库（命名空间 `agent_<id>`；默认工作区里的 `memory.sqlite`，多实例部署可切 PostgreSQL）。SQLite 部署支持把整库打成记忆包，在 Octop / OpenClaw / hermes 之间导出导入；PostgreSQL 部署下所有专家共享固定表（按 namespace 隔离），不提供单专家打包，跨宿主共享就指向同一个 DSN 与 namespace。记忆面板里能看到全部条目、候选和增长曲线。无论细节多复杂，拆开后仍是本章那张图：**对话结束后提炼，每次新提问时想起。**

## 9.3 可运行示例：两轮对话，第二次它就记得你

完整文件 160 行，纯标准库、无第三方依赖（文件头的 import、UTF-8 护栏与 `MEMORY_PATH` 在正文中省略，自己拼文件时补上即可）。两轮演示：第一轮对话结束后提炼入库，第二轮检索注入（真实系统每条新用户消息都会召回一次，这里用「新会话」把前后对比做干净）。本节把它拆成五步——每步先说清「这一步在干什么」，再贴对应的代码；文末附一次典型运行。

### 第 1 步 · 记忆库：存与转正

先看记忆长什么样、怎么存。每条记忆就是一个 dict，三个键名照搬真实源码 octop_memory 的字段——真实源码里它是一张叫 Candidate 的表（字段更多），教学版只留最核心的三列：

```python
# 每条记忆是一个 dict，键名照搬真实源码 octop_memory：
#   candidate_type: Fact / Decision / Task / Preference（源码第五个 ConflictCandidate 表示与旧记忆冲突）
#   importance: high / medium / low
#   assertion: 一句独立成立的事实（否定词必须原样保留——防稀释铁律）


def load_memory(path):
    """把上次保存的记忆读回来；第一次运行没有文件，就是空库。"""
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return []


def save_memory(path, memories):
    """记忆落盘——记忆的生命比单次对话长，这正是它与聊天记录的区别。"""
    path.write_text(json.dumps(memories, ensure_ascii=False, indent=2), encoding="utf-8")


def promote(cands, memories):
    """转正：候选进入正式记忆列表（真实源码由 pipeline/promotion 校验后转正）。"""
    return memories + cands
```

`load_memory` / `save_memory` 让记忆活得比单次对话长；`promote` 就是 9.2 说的「转正」：候选进入正式记忆列表。真实源码的转正默认放行（demotion-only）：置信度和重要度都低才丢，完全重复就合并，直接矛盾才进「冲突 / 待人工」；教学版更粗，候选直接进正式列表。

### 第 2 步 · 召回：命中优先、重要度兜底

每次新的用户提问时，拿这句话去翻记忆（教学演示用「新会话」把对比做干净）。中文没有空格分词，我们用最朴素的办法：两字滑窗当「词」，数 query 和记忆重合了几个片段：

```python
def overlap(query, text):
    """query 与 text 有多少个两字片段重合——中文没有空格，滑窗两字当「词」用。"""
    hits = 0
    for i in range(len(query) - 1):
        if query[i:i + 2] in text:
            hits += 1
    return hits


def recall(query, memories, limit=3):
    """召回：先挑命中的；命中不够，没命中的按重要度从高到低顶上来。"""
    hits = []
    for m in memories:
        if overlap(query, m["assertion"]) > 0:
            hits.append(m)
    if len(hits) < limit:  # 兜底：重要度从高到低补足名额
        for level in ("high", "medium", "low"):
            for m in memories:
                if m not in hits and m["importance"] == level:
                    hits.append(m)
    return hits[:limit]
```

`recall` 是两段式的：先收所有命中的；命中不够 `limit` 条，再按重要度从高到低把没命中的顶上来——**命中优先、重要度兜底**。第 2 轮演示里你会亲眼看到兜底起作用：问「吃饭的地方」，两条记忆只有一条字面命中，另一条靠重要度补位。真实源码的自动召回比这更细：默认只搜原子事实的 FTS 索引（向量是可选增强），命中后按 BM25 / 重要度 / 置信度 / 新近度 / 来源层级五因子重排，再按实体去重、按 token 预算截断；原子不够时才退回原始事件（显式搜索工具才允许跨层）。教学版保留「命中优先 + 重要度兜底」这个最小心跳。

### 第 3 步 · 提炼：用 LLM 从流水账里挑事实

对话静默或结束时调用（教学版在 `main` 里直接调）。提炼质量取决于这份「记忆管家」的岗位说明书——分类、打分、防稀释的规则全部写在 prompt 里：

```python
EXTRACT_PROMPT = """你是记忆管家。从下面这段已结束的对话流水账里提炼「值得长期记住的稳定事实」
（偏好、决定、待办），忽略寒暄闲聊。每条输出三个字段：
- candidate_type：Fact / Decision / Task / Preference 之一
- importance：high / medium / low（涉及健康安全或强烈偏好评 high）
- assertion：一句独立成立的事实。必须保留否定词——「不做 X」绝不能提炼成「做 X」
只输出 JSON 数组，例如：
[{"candidate_type": "Preference", "importance": "high", "assertion": "用户对海鲜过敏"}]

对话流水账：
{dialogue}"""
```

三条字段说明就是源码 CandidateType、重要度、防稀释铁律的投影；真实源码的提炼 prompt 在 octop_memory/pipeline/extractor/prompts.py，思路一致、规则更细——它还要求每条候选带上原文引用、置信度、`promotion_reason`，并会标出 `ConflictCandidate`（和旧记忆冲突）。

**提炼的输入与输出（参考实例）：**

流水账（两句话）：

```text
用户：我对海鲜过敏，平时喜欢爬山，周末常去郊外徒步。
助手：好的，记下了。
```

模型应该只回一个 JSON 数组：

```json
[
  {"candidate_type": "Preference", "importance": "high", "assertion": "用户对海鲜过敏"},
  {"candidate_type": "Fact", "importance": "medium", "assertion": "用户喜欢爬山，周末常去郊外徒步"}
]
```

真实源码里每条候选还带 `verbatim_quote`（原话）、`confidence`、`subject`（挂在哪个实体下）等字段，教学版只留三列。反例也要看清：如果模型把「我对海鲜过敏」提炼成「用户喜欢吃海鲜」，否定词就丢了——这是防稀释事故，这条宁可丢弃重抽，也不能入库。

模型的返回不能直接信，两道小工序兜底：

```python
def _strip_fences(text):
    """容忍模型把 JSON 包进代码围栏：只截取首个 [ 到最后一个 ]。"""
    start, end = text.find("["), text.rfind("]")
    if end <= start:  # 没找到 [ 或 ]：end 为 -1 时 end <= start 恒成立
        raise ValueError(f"模型没有返回 JSON 数组：{text[:120]!r}")
    return text[start:end + 1]


def extract_candidates(raw):
    """提炼：让 LLM 从流水账里挑出值得长期记住的事实，返回候选列表。"""
    reply = chat([{"role": "user", "content": EXTRACT_PROMPT.replace("{dialogue}", raw)}])
    items = json.loads(_strip_fences(reply))
    cands = []
    for it in items:
        if isinstance(it, dict) and it.get("assertion"):
            cands.append({
                "candidate_type": it.get("candidate_type", "Fact"),
                "importance": it.get("importance", "low"),
                "assertion": str(it["assertion"]).strip(),
            })
    return cands
```

prompt 里带着 JSON 示例（含 `{...}` 花括号），所以填入流水账用 `replace` 而不是 `format`——后者会把示例里的花括号当成格式字段报错；`_strip_fences` 截取首个 `[` 到最后一个 `]`，兜住模型爱包代码围栏的毛病；缺 assertion 的条目直接丢弃——宁缺毋滥。

### 第 4 步 · 模型入口 chat()

照例没有新东西：与前九章逐字相同——收一份 messages 历史，调 OpenAI 兼容接口，返回一段文本：

```python
def chat(messages):
    """与第 2 章同一个模型入口：发什么历史，回什么文本。"""
    body = json.dumps({"model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
                       "messages": messages}).encode("utf-8")
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())
    return data["choices"][0]["message"].get("content") or ""
```

记忆管线里有两类 LLM 调用——提炼、注入记忆后的对话——共用这一个入口；真实 Octop 里提炼可以换更便宜的辅助模型，但入口形状不变。

### 第 5 步 · 两轮演示：提炼入库，再靠召回想起

舞台搭好了，演员进场。`main()` 跑两轮对话，第 1 轮走「提炼 → 转正 → 落盘」三拍：

```python
def main():
    memories = load_memory(MEMORY_PATH)

    print("第 1 轮对话（新会话）")
    round1_user = "我对海鲜过敏，平时喜欢爬山，周末常去郊外徒步。"
    print(f"用户：{round1_user}")
    reply1 = chat([{"role": "user", "content": round1_user}])
    print(f"助手：{reply1}")

    # 对话结束：提炼 -> 转正 -> 落盘
    dialogue = f"用户：{round1_user}\n助手：{reply1}"
    cands = extract_candidates(dialogue)
    memories = promote(cands, memories)
    save_memory(MEMORY_PATH, memories)
    print()
    for c in cands:
        print(f"  [提炼 · {c['candidate_type']} · {c['importance']}] {c['assertion']}")
```

第 1 轮的三行就是管线前三拍：`extract_candidates` 提炼、`promote` 转正、`save_memory` 落盘；`dialogue` 就是教学例里的「流水账」——对话原文原样保留，喂给提炼当原材料（真实源码里对应捕获拍的 RawEvent 落库）。

第 2 轮是全章的关键对照——「新会话」：

```python
    print("\n第 2 轮对话（新会话，模型上下文为空）")
    question = "周末推荐个吃饭的地方？"
    hits = recall(question, memories)
    print(f"[召回] 注入 {len(hits)} 条记忆到 system prompt")
    for c in hits:
        print(f"  · {c['assertion']}")

    system_prompt = "你是用户的私人助理。"
    if hits:
        block = "[记忆库 · 关于这位用户的已知事实]\n"
        for c in hits:
            block += f"- {c['assertion']}\n"
        system_prompt += "\n" + block
    print(f"\n用户：{question}")
    reply2 = chat([{"role": "system", "content": system_prompt},
                   {"role": "user", "content": question}])
    print(f"助手：{reply2}")


if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )
    main()
```

`messages[]` 里只有 system（垫了记忆块）和本轮问题——**没有任何历史消息**。模型「记得」海鲜过敏，全靠 `recall` 注入的那几行——「记得你」的从来是系统，不是模型。

以上七块按正文顺序放进一个文件（文件头补上 import、UTF-8 护栏与 `MEMORY_PATH`）、保存为 `ch09_memory.py`；配好 `OPENAI_BASE_URL`（OpenAI 兼容接口地址，本地 Ollama 为 `http://localhost:11434/v1`）、`OPENAI_API_KEY`（可随便填）、`OCTOP_LEARN_MODEL`（模型名）三个环境变量，再执行 `python ch09_memory.py` 即可运行。

（回答内容以模型实际输出为准）

```text
第 1 轮对话（新会话）
用户：我对海鲜过敏，平时喜欢爬山，周末常去郊外徒步。
助手：好的，已记下！您对海鲜过敏，喜欢爬山和周末徒步。之后为您推荐餐厅
时会避开海鲜，安排活动时优先考虑户外路线。

  [提炼 · Preference · high] 用户对海鲜过敏
  [提炼 · Fact · medium] 用户喜欢爬山，周末常去郊外徒步

第 2 轮对话（新会话，模型上下文为空）
[召回] 注入 2 条记忆到 system prompt
  · 用户对海鲜过敏
  · 用户喜欢爬山，周末常去郊外徒步

用户：周末推荐个吃饭的地方？
助手：知道您对海鲜过敏，就不推荐海鲜餐厅了。周末想爬山的话，山脚下有
不少农家菜馆，爬完山吃一顿正合适……
```

把这次运行画成图——建议先看图，再回头读代码：

![第 9 章典型运行：两轮对话，第二次它就记得你](../assets/ch09-typical-run.svg)

试试在第 2 轮问一个与记忆完全无关的问题，观察注入了几条——**检索是为了相关，兜底是为了不漏。**

## 9.4 本章小结

- 模型自己没有记性：每个新会话上下文都是空的。「记得你」的从来是系统，不是模型。
- 记忆管线四拍：捕获（RawEvent 原样落库）→ 提炼（辅助 LLM 产 Candidate）→ 转正（默认放行，冲突与低价值才拦）→ 召回（每条新用户提问查一次，五因子重排 + 去重 + 预算截断）。
- 提炼不是抄句子：分五类（Fact / Decision / Task / Preference / ConflictCandidate）、标重要度和置信度，且守住原文——重要度 high 时必须逐字引用，「不做 Replace」不能提炼成「做 Replace」。
- 两道护栏：流水账每轮就存，提炼默认静默 5 分钟才跑（可改 6 小时间隔或宿主显式触发）；召回每条截断、按实体去重、总量按 token 预算封顶。
- Octop 的 octop_memory 把它做成管线：每专家一个独立记忆库（`agent_<id>` 命名空间，SQLite 或 PostgreSQL），旧记忆废弃不删除；召回默认 FTS 搜原子（向量可选），模型还有 `memory_search` / `memory_get` / `memory_save` 三件显式工具。

---

> **上一章**：[第 8 章 · 知识库：RAG](ch08-knowledge-base-rag.md)
> **下一章**：[第 10 章 · 通道：接入 IM](ch10-channels.md)
