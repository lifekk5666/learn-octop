# 第 8 章 · 知识库：RAG

> **本章 motto：先去档案室找资料，再开口回答。**

![第 8 章主图：提问、图书管理员检索、答题人生成，向量库等着被查](../assets/ch08-knowledge-base-rag.svg)

> **本章要解决的问题**：模型再聪明，也「没读过」你的产品手册——它的训练数据里根本没有这份文件。
> 读完本章你会明白：**让模型懂你的私资料，靠的不是重新训练，而是开口前先把查到的资料塞进 prompt。**
> 这就是 RAG——Octop 知识库的全部原理，也是第 2 章六件回环工具里的第一件。

---

## 8.1 场景引入：闭卷考试与开卷考试

想象两位学生回答同一道题：「我们公司的退货政策是多少天？」学生 A 闭卷硬答——他只记得课本上的通用知识，公司的规定他根本没学过，要么老实承认不会，要么现场编一个听起来像真的。学生 B 开卷作答——先翻到公司手册第 3 页，找到那条「退货期 14 天」，再照着条款写出答案。

LLM 默认在参加闭卷考试：它只「记得」训练数据里出现过的事情。你的产品手册、内部 wiki、上周的会议纪要，统统不在它的记忆里——硬问，得到的要么是「我不了解贵司情况」，要么是一场措辞自信的编造。RAG（Retrieval-Augmented Generation，检索增强生成）给模型办了一张**图书证**：回答之前，先去资料馆查，把查到的几页纸垫在题目下面，再开口。

![第 8 章闭卷与开卷：同一道题，两种答法](../assets/ch08-open-book.svg)

注意两件事：模型本身没有变聪明，是它的考卷变厚了——同一个模型，垫不垫资料，答案天差地别；「查资料」和「写答案」是两个独立步骤——检索负责找，生成负责说，RAG 之所以翻译成「检索**增强**生成」，正是因为生成这一步被检索的结果增强，而非被替换。

## 8.2 概念详解：入库与检索的两个阶段

RAG 翻来覆去只有两个阶段：**入库**（资料进档案室）和**检索**（按题找资料）。

![第 8 章两个阶段：入库离线做一次，检索每次提问都跑](../assets/ch08-two-phases.svg)

读图：阶段一是**离线**的——文档进来时做一次，慢一点无所谓；阶段二是**在线**的——用户每次提问都要跑，必须快。两个阶段被同一个动作串起来：**embedding，把一段文字变成一串浮点数**，语义相近的文字，向量方向也相近。所谓「相似度检索」，就是比较向量夹角的余弦值。

这两个阶段落到一次真实请求里，就是 Octop 的检索流水线：

![第 8 章检索流水线：从用户提问到命中资料](../assets/ch08-pipeline.svg)

流水线上每道工序只回答一个问题：

- **怎么保证私有库不被别人检出来？**——**可见范围隔离**：检索前先按提问者的身份圈定能看哪些库——私有库再怎么被指定，也检不出别人的内容。这是第 14 章权限系统的前哨。
- **为什么只取 top-k？**——**少而准**：只把最相似的 k 块拼进 prompt，塞太多资料反而会稀释模型的注意力。
- **答案怎么做到有据可查？**——**引用标注**：命中的每块资料都带着出处（库名 / 文件名 / 第几块）。
- **流水线坏了怎么办？**——**退回底座**：rerank 重排、知识图谱、字符预算，都是流水线上的可选工序；任何一环出问题，就退回最朴素的向量检索——底保得住，才是流水线。

### Octop 的工程化形态

上面的流程是原理。Octop 的知识库在检索流水线之外，还把「入库」做成了产品：文档拖进面板即自动解析入库（PDF / Word / Markdown / 网页），支持手动添加、按库分组、可见范围设置；每条资料带来源标注，删除与重建索引都是面板上的一键操作。检索侧则由统一的 `retrieve_context` 服务供所有需要资料的模块调用——第 2 章六件回环工具里的第一件就是它。无论面板多花哨，拆开仍是本章那张图：**入库离线做一次，检索每次提问都跑。**

## 8.3 可运行示例：最小 RAG

完整文件 269 行，纯标准库、无第三方依赖（文件头的 import、UTF-8 护栏、`TOP_K` 与 `MAX_FACTS` 在正文中省略，自己拼文件时补上即可）。它内置一篇 8 段的虚构产品手册做语料（「云鹭 X1」是编造的产品，模型训练时不可能见过——正好演示裸问会露怯），跑通「入库 → 检索 → 重排 → 图谱扩边 → 裸问 vs RAG 对比」。本节把它拆成六步——每步先说清「这一步在干什么」，再贴对应的代码；文末附一次典型运行。

### 第 1 步 · 语料与切块

「云鹭 X1」是教学编造的产品，模型训练时不可能见过——正好演示裸问会露怯。真实系统里要先有文档；教学版内置一篇 8 段的虚构产品手册做语料，配一个切块函数：

```python
# 「云鹭 X1」是教学编造的产品，模型训练时不可能见过——正好演示裸问会露怯。
MANUAL = [
    "云鹭 X1 是一款面向办公桌面的护眼智能台灯，机身由铝合金与阻燃塑料构成，"
    "重量约 1.2 千克，随机附赠 12V/1A 电源适配器与 1.5 米双头 Type-C 线。",
    "质保政策：整机自激活之日起质保 24 个月，LED 灯珠单独质保 60 个月；"
    "人为损坏、私自拆机不在质保范围内，维修需凭购买凭证联系官方售后。",
    "防水说明：机身仅有防泼溅能力（IPX4），不可整灯浸泡；若不慎进水，"
    "请立即断开电源，用干布擦干表面后将灯倒置晾干 24 小时，"
    "确认完全干燥后才能重新通电。",
    "恢复出厂设置：长按底座触摸条约 8 秒，指示灯快闪三次即完成重置；"
    "重置不会清除已配对的蓝牙记录，如需彻底清除请同时按住亮度减键。",
    "连接方式：支持蓝牙 5.2 与 2.4GHz Wi-Fi 进行配网，不支持 5GHz 频段；"
    "路由器若开启 MAC 白名单，需先放行设备背面标签上的 MAC 地址。",
    "光学参数：最大亮度 1000 流明，色温 2700K-6500K 无级调节，显色指数 Ra≥95；"
    "学习模式默认 4000K，蓝光权重按 RG0 豁免等级调低。",
    "清洁保养：请用干燥软布擦拭灯罩与机身，禁止使用酒精、香蕉水等有机溶剂，"
    "也不可用水冲洗；顽固污渍可蘸少量清水轻拭后立即擦干。",
    "常见故障：灯体闪烁多为电源功率不足，请确认使用原装 12V/1A 以上适配器；"
    "无法开机时先检查 Type-C 线两端是否插紧，再尝试长按触摸条重置。",
]


def chunk_text(paragraphs):
    """切块：教学版一段一块。真实源码 chunk_text 用「固定窗口 + 重叠」切长文档。"""
    chunks = []
    for text in paragraphs:
        if text.strip():
            chunks.append(text.strip())
    return chunks
```

`MANUAL` 是 8 段语料，`chunk_text` 一段切一块——教学版最朴素。真实系统的切块要讲究得多：固定窗口、块间重叠、按标题分层——但目的都一样：**把长文档拆成一粒粒可独立检索的知识块**。

### 第 2 步 · embedding 与余弦相似度

8.2 说过，「相似度检索」的核心是 embedding——把一段文字变成一串浮点数，语义相近、方向相近。`embed_texts` 是本章的第二种模型入口：前几章调的都是 `/chat/completions`，这里调的是 `/embeddings`：

```python
def embed_texts(texts):
    """调 OpenAI 兼容 /embeddings，把一批文本变成向量（本章的第二种模型入口）。"""
    body = json.dumps({"model": os.environ.get("OCTOP_LEARN_EMBED_MODEL",
                                               "text-embedding-3-small"),
                       "input": texts}).encode("utf-8")
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/embeddings", data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())["data"]
    # 服务端不保证返回顺序：按每条自带的 index 把向量放回对应位置
    vectors = [None] * len(data)
    for item in data:
        vectors[item["index"]] = item["embedding"]
    return vectors


def cosine(a, b):
    """余弦相似度：两个向量夹角的余弦。1 = 方向完全一致，0 = 毫无关系。"""
    dot, na, nb = 0.0, 0.0, 0.0
    for x, y in zip(a, b):
        dot += x * y
        na += x * x
        nb += y * y
    na, nb = math.sqrt(na), math.sqrt(nb)
    return dot / (na * nb) if na and nb else 0.0
```

一个细节值得划重点——**服务端不保证按输入顺序返回向量**，所以每条回包都带着自己的 `index`：先把结果列表按 `len(data)` 摆成一排空位，再按 index 把向量放回原位，向量就不会和原文错位。`cosine` 就是 8.2 说的「比较向量夹角」：分子是点积，分母是两个向量各自的长度——十几行纯数学，没有任何库魔法。

### 第 3 步 · 检索与重排：先多捞，再精选

`search` 是「向量库等着被查」的那个动作：与每个知识块算余弦，取前 `k` 个候选。注意这个 `k` 不是最终名额——重排前要**多捞一些**：`candidate_count` 照搬真实源码的公式，按 k 的 4 倍捞，最少 20、最多 50。

```python
def search(query_vec, chunk_vecs, chunks, k):
    """向量召回：与每个知识块算余弦，取前 k 个候选。"""
    scored = []
    for i, vec in enumerate(chunk_vecs):
        scored.append((cosine(query_vec, vec), i))
    scored.sort(reverse=True)  # 相似度最高的排最前
    hits = []
    for score, i in scored[:k]:
        hits.append((score, i, chunks[i]))
    return hits


def candidate_count(k):
    """重排前先多取一些候选：k 的 4 倍，最少 20、最多 50（真实源码同款公式）。"""
    return max(k, min(max(k * 4, 20), 50))
```

一步步看：`scored.sort(reverse=True)` 把相似度最高的排最前；每条命中带三样东西——相似度、第几块、块原文。`max(k, min(max(k * 4, 20), 50))` 读作「k × 4，夹在 20 到 50 之间，再保证不小于 k」——重排需要一池候选来挑。

向量召回只保证「长得像问题」，不保证「真的能回答」。重排模型把问题与每段原文一起读，给「这段能不能回答」打分——这就是第二种精排工序。`rerank_scores` 调的是第三种模型入口 `/rerank`（Jina / Cohere 的请求形状，SiliconFlow、vLLM、Xinference、TEI 都支持）；没配重排模型、端点报错，就返回 `None`，调用方原样退回向量顺序。

```python
def rerank_scores(query, texts):
    """调 /rerank 给每段文本打分（第三种模型入口）；调用失败返回 None。"""
    body = json.dumps({"model": os.environ.get("OCTOP_LEARN_RERANK_MODEL",
                                               "bge-reranker-v2-m3"),
                       "query": query, "documents": texts,
                       "top_n": len(texts)}).encode("utf-8")
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/rerank", data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
    except Exception:
        return None  # 重排失败：退回向量顺序（真实源码同款兜底）
    results = data.get("results") or data.get("output", {}).get("results") or []
    scores = [0.0] * len(texts)
    for item in results:
        scores[item["index"]] = float(item.get("relevance_score", item.get("score", 0.0)))
    return scores


def rerank(query, hits):
    """按重排分数从高到低排；重排不可用就原样返回。"""
    texts = []
    for hit in hits:
        texts.append(hit[2])
    scores = rerank_scores(query, texts)
    if scores is None:
        return hits
    pairs = []
    for index in range(len(hits)):
        pairs.append((scores[index], index))
    pairs.sort(reverse=True)
    ordered = []
    for score, index in pairs:
        ordered.append(hits[index])
    return ordered
```

`rerank` 只做重排：先把每段原文交给 `/rerank` 拿分数；`None` 就原样返回（源码里的 `_rerank` 也是失败即退回向量顺序）；否则把「分数 + 原位置」配成对、从高到低排，再按位置取回原命中。**召回负责不漏，重排负责准确。**

### 第 4 步 · 知识图谱：按「实体」把检索拐个弯

向量检索靠字面/语义相似；图谱检索靠实体关系——问题里提到「云鹭 X1」，就把它的关系事实和出处块牵出来。真实源码的图是离线建的：`graph_extract` 逐个知识块让 LLM 抽出实体与关系（关系带 1–10 的强度），存进 SQLite / PostgreSQL；检索时只读图。教学版手写一张最小的图，键名与源码 `GraphRelation` 对齐。

```python
# 教学版图谱：实体 -> 关系列表（真实源码由 graph_extract 用 LLM 逐块抽取后入库）
GRAPH = {
    "云鹭 X1": [
        {"label": "质保", "target": "24 个月",
         "description": "整机质保 24 个月，LED 灯珠 60 个月", "chunks": [1]},
        {"label": "防水", "target": "IPX4",
         "description": "仅防泼溅，进水后断电晾干 24 小时", "chunks": [2]},
        {"label": "配网", "target": "2.4GHz Wi-Fi",
         "description": "支持蓝牙 5.2 与 2.4GHz Wi-Fi，不支持 5GHz", "chunks": [4]},
        {"label": "售后", "target": "官方售后",
         "description": "维修需凭购买凭证联系官方售后", "chunks": [1]},
    ],
}
```

`expand_query` 只做一件事：问题里点到哪些实体，就收这些实体的关系（和关系出处）。真实源码的 `GraphExpansion` 就是 `facts` + `chunks` 两个字段：事实最多 8 条（`MAX_FACTS`），出处块只取一跳——关系只花一行上下文，块却要挤掉一条向量命中，隔两跳往往已经跑题。

```python
def expand_query(graph, query):
    """查问题里点到的实体：收关系事实与出处块（源码 GraphExpansion 同形）。"""
    seeds = []
    for name in graph:
        if name in query:
            seeds.append(name)
    facts = []
    chunks = []
    for seed in seeds:
        for rel in graph[seed]:
            line = f"{seed} -> {rel['label']} -> {rel['target']}"
            if rel.get("description"):
                line += f"：{rel['description']}"
            facts.append(line)
            for i in rel["chunks"]:
                if i not in chunks:
                    chunks.append(i)
    return {"facts": facts[:MAX_FACTS], "chunks": chunks}
```

图谱牵出来的块常常「字面不相似」——靠关系而不是措辞命中，按相似度永远排不上来。真实源码的处理是：**只给图谱块留 `k // 4` 个末尾名额**，不跟向量块抢分数：

```python
def with_graph_passages(hits, expansion, chunks, k):
    """给图谱牵出来的块留最后 k // 4 个名额（源码同款逻辑）。"""
    slots = k // 4
    present = []
    for score, i, text in hits[:k]:
        present.append(i)
    extra = []
    for i in expansion["chunks"]:
        if i in present:
            continue
        extra.append((0.0, i, chunks[i]))
        present.append(i)
        if len(extra) == slots:
            break
    kept = hits[:k - len(extra)]
    return kept + extra
```

最后是「增强」落地的位置——查到的资料垫在问题下面，图谱事实另起一小节，同时立下「只依据资料回答」的纪律：

```python
def build_rag_prompt(question, hits, facts):
    """资料 + 图谱事实垫在问题下面，并立下「只依据资料回答」的纪律。"""
    context = ""
    for order, (score, i, text) in enumerate(hits, start=1):
        context += f"【资料{order}】{text}\n\n"
    if facts:
        context += "【图谱事实】\n"
        for fact in facts:
            context += f"- {fact}\n"
    return [
        {"role": "system",
         "content": "你是一位严谨的客服助手。只依据下面的资料回答；"
                    "资料里没有的信息，明确说「资料里没有提到」，不要编造。"},
        {"role": "user", "content": f"资料：\n{context}\n\n问题：{question}"},
    ]
```

system 立纪律（只依据资料、缺料明说），user 垫资料，图谱事实接在资料后面（源码给这块事实留 1/5 的字符预算）。**这条纪律是 RAG 不胡说的关键**：资料里没有的，宁可说「资料里没有提到」，也不许模型拿参数记忆补。

### Octop 里这张图是怎么建出来的

教学版是一张手写的图；Octop 里它是**离线建出来的派生索引**，和向量索引放在一起。建图是可选动作：知识库设置里打开图谱、选一个「抽取模型」（普通聊天模型），再点「构建」——没建图就走纯向量检索。

抽取的做法是**一块一次提问**：把每个知识块连同文件名交给抽取模型，要求只回一段 JSON——实体（名字、类型、一句话描述）加关系（谁 → 什么关系 → 谁、一句话描述、强度 1–10）。模型爱乱写，所以每段都要过校验：名字压成单空格并小写化当「身份证」（`name_key`），同一实体的不同写法由此合到一起；关系两端必须都是这段里列过的实体，自环、空标签、指向没列过的名字一律丢弃；每块最多 15 个实体、20 条关系。一篇文档的块全抽失败就标 `failed`；只失败一部分仍算 `ready`，另记一句「x/y 段没抽出来」。

抽取是**后台慢慢做**的：全局一次只处理一个文档，文档内部用 4 个线程并行抽各块；新文档索引完成后会自动补进已有的图；服务重启时，没抽完的会重新排队。

存下来的不是「拼好的图」，而是**每块一行的原始账**。三张表的分工一眼看懂：

| 表 | 一行是什么 |
|---|---|
| `knowledge_graph_entities` | 某一块里出现过的一个实体：归一化名字键、原名、类型、描述 |
| `knowledge_graph_relations` | 某一块里的一条关系：两端实体的名字键、关系名、描述、强度（1–10） |
| `knowledge_graph_documents` | 某篇文档抽到哪一步：pending / processing / ready / failed，外加错误信息 |

存哪儿？SQLite 部署时，每个知识库旁边一个 `graph.sqlite` 文件；PostgreSQL 部署时改用三张共享表 `public.knowledge_graph_*`，用 `kb_id` 区分知识库。按块存的好处是：删掉或重导一篇文档，只删它自己的行，**不会留下孤儿实体**。

**看一个具体实例。** 假设知识库 `kb_001` 里只有一篇文档 `doc_001`（云鹭 X1 手册），抽取只覆盖了三块（第 1 块质保、第 3 块防水、第 5 块配网）。实体表里躺着的行是：

| doc_id | ordinal | name_key | name | type |
|---|---|---|---|---|
| doc_001 | 1 | `云鹭 x1` | 云鹭 X1 | product |
| doc_001 | 1 | `24 个月` | 24 个月 | time |
| doc_001 | 3 | `云鹭 x1` | 云鹭 X1 | product |
| doc_001 | 3 | `ipx4` | IPX4 | technology |
| doc_001 | 5 | `云鹭 x1` | 云鹭 X1 | product |
| doc_001 | 5 | `2.4ghz wi-fi` | 2.4GHz Wi-Fi | technology |

关系表里躺着的行是（这就是「谁 → 什么关系 → 谁」的真身）：

| doc_id | ordinal | source_key | target_key | label | description | strength |
|---|---|---|---|---|---|---|
| doc_001 | 1 | `云鹭 x1` | `24 个月` | 质保 | 整机质保 24 个月，LED 灯珠 60 个月 | 9 |
| doc_001 | 3 | `云鹭 x1` | `ipx4` | 防水等级 | 仅防泼溅，进水后断电晾干 24 小时 | 8 |
| doc_001 | 5 | `云鹭 x1` | `2.4ghz wi-fi` | 配网 | 支持 2.4GHz Wi-Fi，不支持 5GHz | 7 |

（状态表另有一行：`doc_001 · ready`。）

读取时按「起点键 + 终点键 + 关系名」合并，得到：

| 起点 | 关系 | 终点 | 权重 | 出处块 |
|---|---|---|---|---|
| 云鹭 X1 | 质保 | 24 个月 | 9 | 第 1 块 |
| 云鹭 X1 | 防水等级 | IPX4 | 8 | 第 3 块 |
| 云鹭 X1 | 配网 | 2.4GHz Wi-Fi | 7 | 第 5 块 |

最后喂进 prompt 的展示文本是现场拼的，数据库里并没有这个字符串：

```text
云鹭 X1 -> 质保 -> 24 个月：整机质保 24 个月，LED 灯珠 60 个月
```

起点、终点用的是实体表里最常见的原名，中间是关系名，冒号后面是关系描述。**强度 = 原文把这条关系说得多明确（1 很含糊、10 直说）；权重 = 同一条关系在各块的强度之和。** 所以「质保」如果在另一块又被提了一次（强度 3），读取时的权重就是 9 + 3 = 12，排得更靠前。

读取时才合并成「图」：同一 `name_key` 的多行合成一个实体（提及次数 = 行数，名字取最常见的写法，描述取最长的一条）；同一组（起点、终点、关系名）的多条关系合成一条（权重 = 各块强度之和，出处块一并记下）。检索拿到的是「实体 + 关系 + 出处」的成品视图，数据库里存的却是归一化的块级原始行——一句话概括：**抽取按块记账，读取时才拼图。**

### 第 5 步 · 模型入口 chat()

照例没有新东西：与第 2 章一字不差——发什么历史，回什么助手消息：

```python
def chat(messages):
    """与第 2 章同一个模型入口：发什么历史，回什么助手消息。"""
    body = json.dumps({"model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
                       "messages": messages}).encode("utf-8")
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions", data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]
```

RAG 不需要改模型入口——它只是**在调用之前多做了两步**（检索、拼 prompt），调用本身还是那个调用。

### 第 6 步 · main()：入库、检索、重排、图谱、裸问 vs RAG

舞台搭好了。`main()` 按 8.2 的两个阶段走一遍——阶段一入库（离线做一次），阶段二检索（每次提问都跑：向量召回 → 重排 → 图谱扩边）：

```python
def main():
    question = "云鹭 X1 台灯的质保期是多久？如果不小心进水了，应该怎么处理？"
    print(f"用户：{question}\n")

    # 阶段一：入库（离线做一次：文档 -> 切块 -> embedding -> 向量库）
    chunks = chunk_text(MANUAL)
    print(f"[入库] 切块：{len(MANUAL)} 段语料 -> {len(chunks)} 个知识块")
    chunk_vecs = embed_texts(chunks)
    print(f"[入库] 向量化完成，每个知识块是一个 {len(chunk_vecs[0])} 维向量\n")

    # 阶段二：检索（问题 -> embedding -> 向量召回 -> 重排 -> 图谱扩边）
    query_vec = embed_texts([question])[0]
    fetch_k = candidate_count(TOP_K)
    hits = search(query_vec, chunk_vecs, chunks, fetch_k)
    print(f"[检索] 问题向量化，与 {len(chunks)} 个知识块逐一算余弦，候选名额 {fetch_k}")
    print(f"[重排] /rerank 对 {len(hits)} 个候选重新打分（没配重排模型就保持向量顺序）")
    hits = rerank(question, hits)
    for score, i, text in hits[:TOP_K]:
        print(f"[命中] 第 {i + 1} 块（得分 {score:.2f}）：{text[:18]}…")
    expansion = expand_query(GRAPH, question)
    print(f"[图谱] 实体关系 {len(expansion['facts'])} 条，牵出 {len(expansion['chunks'])} 个块")
    if expansion["chunks"]:
        print(f"[图谱] 用最后 {TOP_K // 4} 个名额补进图谱块")
    hits = with_graph_passages(hits, expansion, chunks, TOP_K)
```

[入库] 两行日志显示切块与向量化；[检索]/[重排]/[命中] 显示「先多捞、再精选」的 top-k；[图谱] 显示图谱牵出了几条事实、几个块。

然后是本章的高潮——**同一个问题问两次**，一次裸问，一次垫资料：

```python
    # 对比一：裸问——模型只能靠参数记忆硬猜
    print("\n[裸问] 不带资料：")
    bare = chat([{"role": "system", "content": "你是一位有用的助手。"},
                 {"role": "user", "content": question}]).get("content") or ""
    print(f"裸问回答：{bare}\n")

    # 对比二：有 RAG——资料 + 图谱事实垫在问题下面再回答
    print("[RAG] 先检索后回答：")
    rag = chat(build_rag_prompt(question, hits, expansion["facts"])).get("content") or ""
    print(f"RAG 回答：{rag}")


if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )
    main()
```

注意裸问也走同一个 `chat`——变量只有一个：资料垫不垫。

以上十一块按正文顺序放进一个文件（文件头补上 import、UTF-8 护栏、`TOP_K` 与 `MAX_FACTS`）、保存为 `ch08_rag.py`。本章有**三个模型入口**：`/chat/completions`、`/embeddings`、`/rerank`；必填四个环境变量——`OPENAI_BASE_URL`（OpenAI 兼容接口地址，本地 Ollama 为 `http://localhost:11434/v1`）、`OPENAI_API_KEY`（可随便填）、`OCTOP_LEARN_MODEL`（对话模型，Ollama 例如 `qwen2.5:7b`）、`OCTOP_LEARN_EMBED_MODEL`（向量模型，Ollama 例如 `nomic-embed-text`）。重排模型可选：`OCTOP_LEARN_RERANK_MODEL`（例如 `bge-reranker-v2-m3`），没配或服务不支持 `/rerank` 时自动退回向量顺序，不影响运行。配好后执行 `python ch08_rag.py` 即可运行。

（数值取决于向量/重排模型；没配重排模型时 [重排] 之后保持向量顺序）

```text
用户：云鹭 X1 台灯的质保期是多久？如果不小心进水了，应该怎么处理？

[入库] 切块：8 段语料 -> 8 个知识块
[入库] 向量化完成，每个知识块是一个 1536 维向量

[检索] 问题向量化，与 8 个知识块逐一算余弦，候选名额 20
[重排] /rerank 对 8 个候选重新打分（没配重排模型就保持向量顺序）
[命中] 第 2 块（得分 0.92）：质保政策：整机自激活之日起质保 24 个月…
[命中] 第 3 块（得分 0.88）：防水说明：机身仅有防泼溅能力（IPX4）…
[命中] 第 1 块（得分 0.41）：云鹭 X1 是一款面向办公桌面的护眼智能台灯…
[命中] 第 7 块（得分 0.35）：清洁保养：请用干燥软布擦拭灯罩与机身…
[图谱] 实体关系 4 条，牵出 3 个块
[图谱] 用最后 1 个名额补进图谱块

[裸问] 不带资料：
裸问回答：很抱歉，我没有关于「云鹭 X1」这款产品的资料……

[RAG] 先检索后回答：
RAG 回答：整机质保 24 个月，LED 灯珠单独质保 60 个月；不慎进水应立即断电，
擦干表面后倒置晾干 24 小时，确认完全干燥后再通电。
```

注意 [图谱] 那两行：第 4 块（连接方式 / 不支持 5GHz）字面与问题并不相似，是按「云鹭 X1」的实体关系牵出来、补进末尾名额的——相似度检索永远捡不到它；而 [图谱事实] 里的四条关系，会跟着资料一起垫进 RAG 的 prompt。

把这次运行画成图——建议先看图，再回头读代码：

![第 8 章典型运行：裸问 vs 有 RAG，同一问题两个答案](../assets/ch08-typical-run.svg)

试试把 `build_rag_prompt` 里 system 那条纪律删掉再运行：资料还在，但模型开始「自由发挥」，把训练数据里的通用台灯知识也混进来——**资料垫进去只是给了原料，纪律才保证答案只出自原料。**

## 8.4 本章小结

- RAG = 检索增强生成。模型没变聪明，是考卷变厚了：检索负责找，生成负责说。
- 两个阶段被同一个动作串起来：入库（切块 → embedding → 向量库，离线做一次）与检索（问题 embedding → 多捞候选 → 重排 → 图谱扩边 → 拼 prompt，每次都跑）。
- 三种模型入口：`/chat/completions`、`/embeddings`、`/rerank`；向量回包不保证顺序，要按 `index` 归位。
- 重排是第二轮排序：先按 `candidate_count` 多捞（k 的 4 倍、夹在 20–50），再用 `/rerank` 分数取前 k；重排失败就退回向量顺序。
- 图谱走实体：图由 `graph_extract` 离线用 LLM 逐块抽取；检索时 `expand_query` 收关系事实（最多 `MAX_FACTS` = 8 条）与一跳块，图谱块只占 `k // 4` 个末尾名额，不与向量块抢分数。
- 「增强」落在两个动作上：system 立纪律（只依据资料、缺料明说），user 垫资料与图谱事实。
- Octop 的检索流水线在朴素 RAG 之上加了范围隔离、rerank、引用标注等工序——但坏了就退回普通向量检索，底保得住。

---

> **上一章**：[第 7 章 · 技能与插件](ch07-skills-and-plugins.md)
> **下一章**：[第 9 章 · 记忆](ch09-memory.md)
