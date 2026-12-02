# 第 14 章 · 多用户与安全

> **本章 motto：能力越大，闸门越要结实。**

![第 14 章主图：请求带着门禁卡，过门卫的权限闸门，放行才轮到 Agent 动手](../assets/ch14-multiuser-and-security.svg)

> **本章要解决的问题**：第 3 章给每位用户分了独立的「房间」，但没回答更要命的问题——
> **谁能拿到房卡？拿到之后，哪些门他推得开？** 一个能删文件、执行命令、连接网络的 agent，
> 一旦谁都能使唤、什么请求都放行，就是一颗定时炸弹。
> 读完本章你会明白：**拦住危险动作的从来不是模型的「自觉」，而是令牌、角色和一道代码写成的权限闸门。**

---

## 14.1 场景引入：一位较真的公寓门卫

想象一栋高档公寓的门卫亭。老门卫胸前挂着一大串钥匙，手边立着一块盾牌，身后就是通往楼内的大门，门楣上刻着四个字：权限闸门。每个要进门的人都要过他这一关：

1. 访客递上一张门禁卡。门卫先**验真伪**：卡上的防伪纹路是物业用钢印盖的，仿造者能印出一模一样的字，却造不出一模一样的钢印——纹路对不上，当场作废。
2. 再**看有效期**：过期的卡哪怕纹路再真，也进不去。
3. 卡是真的，门卫**看卡面级别**：业主卡能开全部的门，访客卡只开大厅和会议室。
4. 访客说要进配电房检修。这扇门不在访客卡的范围里，门卫拿起内线电话**请示业主**：「有人要动配电房，您批吗？」业主说批，才递钥匙；说不批，就只能门外等。
5. 无论最后放行还是拒绝，门卫都在登记簿上**记一笔**：谁、何时、想进哪扇门、批没批。

注意两件事：门卫认卡不认脸——卡是唯一凭证，验的是钢印和有效期，说破天纹路对不上就是不放行；决定「能不能进配电房」的，从来不是访客的嘴，而是卡面级别和那通请示电话——危险动作的开关握在流程和人工审批手里。

Agent 就是这栋公寓。它手里那串「钥匙」能删文件、执行命令、连接网络——在多用户平台里，每个请求都带着一张卡（令牌）进来，过了门卫才轮得到模型说话。在 AI 工程里，这套流程有个精确的说法：**先验身份，再判角色，最后在每个危险动作前过一道代码写的闸门。**

## 14.2 概念详解：一次请求的安检流水线

一道请求从进门到动手，按顺序走下来是这样：

![第 14 章安检流水线：请求到达 → 验令牌 → 角色判定 → 权限闸门的三条出口](../assets/ch14-pipeline.svg)

读图：真正要裁决的只有危险工具；它们想走到执行，只有两条路——yolo 直通，或 ask 被人工点头。普通工具（列目录、读文件）不进审批队列，直接放行。模型自己没有任何一条绕过闸门的小路；而且「拒绝」不是报错，是一条和「成功」平级的正常出口。

**支撑这条流水线的只有三个数据结构：**

| 结构 | 角色 | 类比 |
|---|---|---|
| HMAC 令牌 | 防伪门禁卡：载荷（用户、角色、过期时间）+ 签名，改一个字节就露馅 | 钢印盖纹的门禁卡 |
| 角色与权限表 | 卡面级别：admin 全通，member 按清单授权 | 业主卡 / 访客卡 |
| 权限闸门 | 每个工具调用前的最后一关：yolo 放行 / ask 拦下来等人工 | 门卫 + 内线请示 |

**为什么签名能防伪？** 签名 = HMAC（密钥，载荷）。载荷人人可见，密钥只有服务器握着：攻击者可以把 `member` 改成 `admin`，但他算不出改完之后的正确签名，校验一比就露馅。校验时还要用恒时比较（`compare_digest`），连「先比哪一位」这样的时间侧信道都堵死。过期时间 `exp` 是第二道锁——卡再真，过期也作废。整套校验必须 **fail-closed**：任何看不懂、验不过的令牌一律拒收，绝不「当 guest 放行」。

**闸门的三条设计铁律：**

- **闸门是代码，不是提示词。** 在 system prompt 里写「请你别删文件」挡不住诱导；`if tool in DANGEROUS_TOOLS` 挡得住。
- **免审是特权，不是默认。** 闸门一旦开着，起点就是 ask；要跳过审批，必须有人显式选择——按会话开，或按工具加白名单。把危险动作的默认值反过来，等于没设闸门。
- **拒绝是正常输出。** 把「已拒绝 + 原因」作为工具结果塞回上下文，模型会向用户解释并体面收尾，而不是崩溃或硬编一个结果。

### Octop 把这套安检工程化成了四道关卡

上面的迷你闸门是原理。Octop 是多用户平台，同样的动作在生产环境里长成了四道关卡，每道只回答一个问题：

- **登录怎么防伪？**——**登录与令牌（auth）**：登录成功签发 HS256——也就是 HMAC-SHA256——的 JWT，载荷带用户、角色、用途（access / MFA 挑战 / 重认证）和过期时间；缺用途字段的令牌一律 fail-closed（唯一例外是给未启用 MFA 的存量用户留的兼容通道）。MFA 两步验证、LDAP / 飞书 / 企微 / 钉钉 / OIDC 这些企业登录，以及登录验证码，都是在这条门禁线上加装的附加关卡。
- **普通用户能开哪些功能？**——**角色与权限点（users）**：内置 admin 与普通用户两级；普通用户按「权限点」清单授权，每个权限点管的是「能不能进那个管理页、能不能改那套配置」——聊天和只读从来不设卡。admin 绕过一切检查，而清单里没有的、名字不认识的权限点一律拒绝。角色模板把一批权限点打包，邀请新用户时按模板发放。
- **权限之外还管什么？**——**资源策略（users/policies）**：权限点管「能不能用」，策略管「用多大」——工作区根目录、token 配额、最多能建几个专家、允许哪几类执行后端，都能按用户限定。
- **危险工具谁来拦？**——**HITL 工具闸门与留痕（security）**：全局安全策略（HITL 总开关，出厂是关的，管理员按需打开）加上每个会话可选的 ask / allow_all / allow_tools 模式，决定每次工具调用是否暂停等人工审批；命令防护规则分 block / warn / require_approval 三档（出厂停在 warn），按档处理危险 shell 命令；审计日志记下策略变更、防护规则改动这类系统级事件，事后可追责。

与第 2 章接轨：这道闸门就叠在那个 while 循环的「拍 3」上——执行工具之前多验一道。**上一章讲循环怎么跑，本章讲它凭什么被允许跑。**

## 14.3 可运行示例：给最小 Agent 装一道闸门

完整文件约 238 行，纯标准库、无第三方依赖（文件头的 import、UTF-8 护栏与 `SECRET` 密钥在正文中省略，自己拼文件时补上即可）。同一个 agent、同一份请求，换 admin 和 member 两种身份各跑一遍。本节把它拆成六步——每步先说清「这一步在干什么」，再贴对应的代码；文末附一次典型运行。

### 第 1 步 · 门禁卡：HMAC 令牌的签发与校验

先看门禁卡怎么造、怎么验。签名 = HMAC（密钥，载荷）——载荷人人可见，密钥只有服务器握着：

```python
USERS = {
    # 教学桩：真实项目里口令哈希落库，这里明文只为演示「角色」这个字段
    "boss": {"password": "admin-pw", "role": "admin"},
    "intern": {"password": "member-pw", "role": "member"},
}


def sign_token(secret, username, role, ttl_seconds=300):
    """签发令牌：JSON 载荷 + HMAC-SHA256 签名，形如「载荷.签名」。"""
    payload = {"sub": username, "role": role, "exp": int(time.time()) + ttl_seconds}
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    sig = hmac.new(secret, body, hashlib.sha256).hexdigest()
    return body.decode() + "." + sig


def verify_token(secret, token):
    """校验令牌：签名对不上或已过期一律返回 None（fail-closed，宁拒勿放）。"""
    try:
        body, sig = token.rsplit(".", 1)
    except ValueError:
        return None  # 格式不对：没有签名段
    expect = hmac.new(secret, body.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expect):
        return None  # 载荷被篡改：签名对不上
    payload = json.loads(body)
    if payload.get("exp", 0) < time.time():
        return None  # 过期卡
    return payload
```

校验的每一个分支都在 fail-closed：格式不对、签名对不上、过期——一律返回 `None`，绝不「当 guest 放行」。`token.rsplit(".", 1)` 是从右边按点切一次，把「载荷」和「签名」分成两段。`compare_digest` 是恒时比较，连「先比哪一位」这样的时间侧信道都堵死；真实系统里登录签发的 JWT（HS256）就是这套原理的工业版。想最快体会签名防伪，看第 6 步那段自检：脚本现场把令牌载荷里的 `role` 从 `member` 改成 `admin` 再校验——签名立刻对不上。

### 第 2 步 · 工具表：Agent 的「手」（delete_file 在拦截名单上）

再给 agent 配一套工作区工具——三个函数、一张手写说明书，与第 11 章同一套写法：

```python
WORKSPACE = {}


def reset_workspace():
    """每种身份开跑前把工作区复原，两次演示互不干扰。"""
    WORKSPACE.clear()
    WORKSPACE.update({
        "notes/todo.txt": "给 Agent 装一道权限闸门",
        "notes/tmp.txt": "临时草稿，待清理",
        "report.md": "季度报告 v1",
    })


def list_files():
    """看看工作区里有什么。"""
    return {"files": sorted(WORKSPACE)}


def read_file(path):
    """读一个文件。"""
    if path not in WORKSPACE:
        return {"error": f"文件不存在: {path}"}
    return {"path": path, "content": WORKSPACE[path]}


def delete_file(path):
    """删一个文件（危险动作：在拦截名单里）。"""
    if path not in WORKSPACE:
        return {"error": f"文件不存在: {path}"}
    content = WORKSPACE.pop(path)
    return {"deleted": path, "had_content": content, "remaining": sorted(WORKSPACE)}


TOOLS = {"list_files": list_files, "read_file": read_file, "delete_file": delete_file}

# 拦截名单：这类工具在 ask 模式下必须人工批准，yolo 之外一律不自动执行
DANGEROUS_TOOLS = {"delete_file"}
```

`delete_file` 会动数据——它上了 `DANGEROUS_TOOLS` 拦截名单，这正是第 3 步闸门要拦的对象。三份说明书：

```python
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "delete_file",
            "description": "删除工作区里的一个文件（危险操作）",
            "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                           "required": ["path"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "列出工作区里的全部文件",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取工作区里某个文件的内容",
            "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                           "required": ["path"]},
        },
    },
]
```

说明书与第 11 章同一套写法；区别只在多了一张 `DANGEROUS_TOOLS` 拦截名单——它决定哪些工具在 ask 模式下要请示人工。

### 第 3 步 · 权限闸门：每个工具调用前的最后一关

闸门是一个类：裁决只看角色、模式和一张名单，与模型毫无关系：

```python
AUDIT_LOG = []  # 留痕：放行和拒绝都记一笔


class PermissionGate:
    """按「角色 + 会话模式」裁决工具调用（真实源码里叫 HitlSessionPolicy）。"""

    def __init__(self, actor, role, mode):
        self.actor = actor
        self.role = role
        self.mode = mode  # "yolo"（全部放行）或 "ask"（危险工具拦截审批）

    def check(self, tool_name, arguments):
        """返回（是否放行, 一句话理由）。理由会写进审计日志。"""
        if self.role == "admin" and self.mode == "yolo":
            return True, "yolo 放行"
        if tool_name in DANGEROUS_TOOLS:
            answer = input(
                f"  [审批] {self.actor} 的 Agent 想调用 {tool_name}({arguments})，"
                "允许吗？(y/n) "
            ).strip().lower()
            if answer == "y":
                return True, "人工批准"
            return False, "人工拒绝"
        return True, "普通工具放行"
```

admin 配 yolo（自动放行）；member 配 ask（危险工具拦下来等人工批）——这是教学版的排法，只为把两种结局摆在一起看。闸门本身仍是纯代码规则，不依赖模型「自觉」——提示词可以被诱导，代码不会。真实 Octop 里「问不问」不由角色决定，而是**每个会话自己的粘性设置**（`threads.hitl_policy`，三选一：`ask` / `allow_all` / `allow_tools`）；裁决逻辑就是 `HitlSessionPolicy.allows()`，它只回答一句话：这条工具要不要弹审批。弹出来之后怎么排队、怎么答复，是网关审批协调器的活，不在这一个类里。教学版把这段缩成「角色定模式 + 一个 check」，裁决的形状一样。

### 第 4 步 · 模型入口 chat()

照例没有新东西：与第 11/13 章同款——发什么历史，回什么助手消息，原样交还：

```python
def chat(messages, tools=None):
    """与第 2 章同一个模型入口：发什么历史，回什么助手消息，原样交还。"""
    body = {"model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
            "messages": messages}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]
```

### 第 5 步 · 循环：与第 2 章同一个循环，只在「拍 3」前加了闸门

四拍循环一字未改，只在拍 3 执行工具之前先过 `gate.check`：

```python
def run_agent(user_question, tools, schemas, gate, max_steps=8):
    """第 2 章的四拍循环，唯一的差别：拍 3 执行工具之前先过 gate.check。"""
    messages = [{"role": "user", "content": user_question}]

    for step in range(1, max_steps + 1):
        msg = chat(messages, tools=schemas)  # 拍 1：问模型下一步干什么
        messages.append(msg)                 # 助手消息原样进历史

        if not msg.get("tool_calls"):        # 拍 4：模型不动手了 = 任务结束
            return msg.get("content") or ""

        for call in msg["tool_calls"]:       # 拍 2：模型想动手；拍 3：闸门裁决后执行
            name = call["function"]["name"]
            args = json.loads(call["function"]["arguments"] or "{}")
            print(f"[Agent] 模型想调用 {name}{args}")
            allowed, reason = gate.check(name, args)
            AUDIT_LOG.append(f"{gate.actor:<8} {name:<12} {reason}")
            if allowed:
                print(f"[Agent] 闸门放行（{reason}）")
                result = tools[name](**args)
                print(f"[Agent] 工具返回 {result}")
            else:
                # 拒绝也是正常结果：把原因作为工具结果塞回去，模型会体面收尾
                print(f"[Agent] 闸门拦截（{reason}）：把「已拒绝」塞回上下文")
                result = {"denied": True, "reason": reason}
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result, ensure_ascii=False)})

    return "(已达最大步数，强制停止)"
```

与第 11 章对照：循环骨架没动，只在「拍 3」里多出这么几段——`gate.check(...)` 裁决、`AUDIT_LOG` 留痕、以及被拒时把原因当工具结果塞回上下文。`f"{gate.actor:<8}"` 里的 `:<8` 是「左对齐、占 8 格」的排版写法，只为日志对齐。安全层与 LLM 的分工在这里一目了然：令牌签发、校验、闸门裁决全是纯代码，不联网、不问模型；模型只负责两件事——决定调什么工具，以及被拒之后怎么向用户解释。这正是「模型输出意图，代码执行意图」的安全版：**模型输出意图，闸门裁决意图。**

### 第 6 步 · 入口：先自检，再让两种身份各跑一遍

入口先跑一段自检——不联网、不问模型，纯代码逻辑，三张假卡全过一遍：

```python
if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )

    print("[自检] 安全层自检（不联网、不问模型，纯代码逻辑）：")
    token = sign_token(SECRET, "intern", USERS["intern"]["role"])
    payload = verify_token(SECRET, token)
    assert payload is not None  # 刚签的卡必然有效
    print(f"[自检] 正常令牌：通过（sub={payload['sub']}, role={payload['role']}, 5 分钟有效）")

    forged = token.replace('"role":"member"', '"role":"admin"')
    verdict = "拒收" if verify_token(SECRET, forged) is None else "竟通过（不应该！）"
    print(f"[自检] 把载荷里的 role 改成 admin 再验：{verdict}")

    expired = sign_token(SECRET, "intern", "member", ttl_seconds=-10)
    verdict = "拒收" if verify_token(SECRET, expired) is None else "竟通过（不应该！）"
    print(f"[自检] 过期令牌：{verdict}")
```

三连全过，说明「钢印」有效。然后同一个 agent、两种身份、同一份请求——闸门面前，身份说了算：

```python
    question = "帮我清理工作区：删掉 notes/tmp.txt。"

    for username in ("boss", "intern"):
        row = USERS[username]
        payload = verify_token(SECRET, sign_token(SECRET, username, row["role"]))
        assert payload is not None
        role = payload["role"]
        mode = "yolo" if role == "admin" else "ask"  # 角色决定会话模式
        gate = PermissionGate(username, role, mode)

        reset_workspace()
        print(f"\n[身份] {username}（{role} · {mode} 模式）")
        print(f"用户：{question}")
        answer = run_agent(question, TOOLS, TOOL_SCHEMAS, gate)
        print(f"Agent：{answer}")

    print("\n[留痕] 审计日志：")
    for line in AUDIT_LOG:
        print("  " + line)
```

两种身份跑完，[留痕] 把每次裁决原样列出——谁、想调什么、批没批。

以上八块按正文顺序放进一个文件（文件头补上 import、UTF-8 护栏与 `SECRET` 密钥）、保存为 `ch14_permissions.py`；配好 `OPENAI_BASE_URL`（OpenAI 兼容接口地址，本地 Ollama 为 `http://localhost:11434/v1`）、`OPENAI_API_KEY`（可随便填）、`OCTOP_LEARN_MODEL`（模型名）三个环境变量，再执行 `python ch14_permissions.py` 即可运行（member 段出现审批提示时输入 `y` 或 `n`）。

（模型回复因模型而异；**拦不拦得住由代码决定，与模型无关**。member 段的审批提示出现时输入 `n`，再跑一次输入 `y` 可以看到人工放行的另一半路径）

```text
[自检] 安全层自检（不联网、不问模型，纯代码逻辑）：
[自检] 正常令牌：通过（sub=intern, role=member, 5 分钟有效）
[自检] 把载荷里的 role 改成 admin 再验：拒收
[自检] 过期令牌：拒收

[身份] boss（admin · yolo 模式）
用户：帮我清理工作区：删掉 notes/tmp.txt。
[Agent] 模型想调用 delete_file{'path': 'notes/tmp.txt'}
[Agent] 闸门放行（yolo 放行）
[Agent] 工具返回 {'deleted': 'notes/tmp.txt', 'had_content': '临时草稿，待清理',
                  'remaining': ['notes/todo.txt', 'report.md']}
Agent：已删除 notes/tmp.txt，工作区现在还剩 notes/todo.txt 和 report.md。

[身份] intern（member · ask 模式）
用户：帮我清理工作区：删掉 notes/tmp.txt。
[Agent] 模型想调用 delete_file{'path': 'notes/tmp.txt'}
  [审批] intern 的 Agent 想调用 delete_file({'path': 'notes/tmp.txt'})，允许吗？(y/n) n
[Agent] 闸门拦截（人工拒绝）：把「已拒绝」塞回上下文
Agent：好的，删除请求被人工拒绝了——notes/tmp.txt 仍完整保留在工作区，我没有做任何改动。

[留痕] 审计日志：
boss     delete_file  yolo 放行
intern   delete_file  人工拒绝
```

把这次运行画成图——建议先看图，再回头读代码：

![第 14 章典型运行：同一个 agent，两种身份](../assets/ch14-typical-run.svg)

## 14.4 本章小结

- 多用户安全是一条流水线：验令牌（HMAC 签名 + 有效期）→ 判角色（admin / member + 权限点）→ 每个工具调用前过权限闸门 → 执行并留痕。
- HMAC 签名让令牌无法伪造：载荷人人可见、密钥只有服务器知道，改一个字节签名就对不上；校验一律 fail-closed。
- 闸门是代码不是提示词：yolo 直接放行、ask 把危险工具拦下来等人工批 y/n；拒绝是正常出口，塞回上下文让模型体面收尾。
- 执行必留痕：教学版把每次放行与拒绝都写进自己的审计日志；真实 Octop 的审计日志记的是策略与系统级事件，被拒的工具调用则留在会话历史里。
- Octop 把这套工程化为四道关卡：登录签发 JWT（HS256）、角色模板 + 权限点、资源策略（配额 / 工作区 / 后端类型）、HITL 工具闸门 + 命令防护 + 审计日志。

---

> **上一章**：[第 13 章 · ACP 协议](ch13-acp-protocol.md)
> **下一章**：[第 15 章 · 动手组装 Mini-Octop](ch15-mini-octop.md)
