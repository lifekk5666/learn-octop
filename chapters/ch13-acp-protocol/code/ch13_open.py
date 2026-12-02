"""ch13 —— 迷你 ACP 宿主：stdin/stdout 上的 JSON-RPC，指挥本机 opencode。"""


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
