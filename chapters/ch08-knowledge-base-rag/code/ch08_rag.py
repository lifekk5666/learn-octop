"""ch08 —— 最小 RAG：先去「档案室」找资料，再开口回答。

纯标准库。入库（离线一次）：文档 -> 切块 -> embedding -> 向量库；
检索（每次提问）：问题 -> embedding -> 向量召回 -> 重排 -> 图谱扩边 -> 拼 prompt。
"""

from __future__ import annotations

import json
import math
import os
import sys
import urllib.request

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TOP_K = 4  # 最终拼进 prompt 的块数；重排前先多捞候选
MAX_FACTS = 8  # 图谱事实最多注入几条（源码 MAX_FACTS）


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
