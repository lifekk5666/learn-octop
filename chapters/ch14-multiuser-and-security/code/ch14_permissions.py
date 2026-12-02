"""ch14 —— 极简安全层：HMAC 令牌 + 角色判定 + 工具前的权限闸门。

纯标准库，无第三方依赖。同一份请求、同一个 agent、两种身份各跑一遍：
admin 走 yolo 直接放行，member 走 ask 被闸门拦下来等人工批 y/n。
安全层（令牌 / 闸门 / 留痕）是纯代码，不联网、不问模型——入口先跑一段自检。
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
import time
import urllib.request

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# 签名密钥：只有服务器知道。生产环境从密钥库 / 环境变量取，绝不写进代码仓库
SECRET = b"octop-learn-ch14-demo-secret"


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
