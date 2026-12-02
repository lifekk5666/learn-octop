"""ch07 —— 技能与插件：能力靠声明接入，靠路由执行。

一位助理同时挂四种行头：内置工具 now、技能「跑步顾问」（SKILL.md 整本进 system）、
插件 get_weather（plugin.yaml + setup(ctx) 落盘装载）、官方文件 MCP 服务器（npx 拉起）。
四路汇成同一张菜单，模型按名字点单，分发层路由到真实执行处。
"""


# 文件头：抄到 ch07_tools.py 最上面
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import runpy
from datetime import datetime
from pathlib import Path

MAX_STEPS = 6


def now():
    """查当前时间（内置工具：函数本体和声明都手写在代码里）。"""
    return {"time": datetime.now().strftime("%H:%M")}


# 来源一 · 内置：第 2 章的原味——函数本体和 schema 都手写在代码里
BUILTIN = {
    "now": (now, {"name": "now", "description": "查询当前时间",
                  "parameters": {"type": "object", "properties": {}, "required": []}}),
}

# 来源二 · 技能：SKILL.md 说明书包——不上菜单，整本塞进 system prompt
SKILL_MD = """\
---
name: running-advisor
description: 判断今天是否适合跑步
---

# 跑步顾问手册
1. 下结论前先调用天气工具拿真实数据，不要凭感觉。
2. 气温 18–28°C 且风力不超过 4 级 → 适合跑步；否则给出替代建议。
3. 结论要附一条穿衣提醒。
"""


PLUGIN_YAML = """\
id: weather-plugin
version: 0.1.0
kind: tool
entry: weather_plugin.py
"""

PLUGIN_SOURCE = '''\
def get_weather(city: str):
    """查询城市今天的天气。教学桩：返回固定数据。"""
    return {"city": city, "weather": "晴", "temp_c": 18, "wind": "3级"}


def setup(ctx):
    """插件入口：宿主装载时调用一次，ctx.tool 把函数登记成工具。"""
    ctx.tool("get_weather", get_weather, description="查询某个城市今天的天气")
'''


class PluginContext:
    """插件在 setup(ctx) 里拿到的那只「手」：两只抽屉，一只放声明，一只放函数。"""

    def __init__(self):
        self.schemas = {}   # 名字 -> 声明（唯一会摆到模型面前的东西）
        self.dispatch = {}  # 名字 -> 函数（永远留在进程里执行）

    def tool(self, name, fn, description=""):
        """插件调用这一句 = 把一道菜写进菜单。"""
        params = {}
        for arg in fn.__annotations__:            # 函数签名上写了哪些参数
            if arg != "return":                   # return 是返回值，不算参数
                params[arg] = {"type": "string"}  # 教学版：参数一律当字符串
        self.dispatch[name] = fn                  # 函数本体，留在进程里
        self.schemas[name] = {                    # 只有这份声明会上桌
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": params,
                           "required": list(params)},
        }


def read_manifest(path):
    """把平铺的 key: value 逐行读成字典。"""
    manifest = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if ":" in line:
            key, value = line.split(":", 1)   # 只从第一个冒号切开
            manifest[key.strip()] = value.strip()
    return manifest


def load_plugin(plugin_dir):
    """装载三连：读名片 -> 把入口文件跑一遍 -> 调它的 setup(ctx)。"""
    manifest = read_manifest(plugin_dir / "plugin.yaml")   # ① 读名片
    entry = plugin_dir / manifest["entry"]                 # ② 名片指向的入口文件
    namespace = runpy.run_path(str(entry))                 #    跑一遍，拿到里面定义的名字
    ctx = PluginContext()
    namespace["setup"](ctx)                                # ③ 递手：插件自己登记自己
    return ctx


class ManagedMCPClient:
    """现成 MCP 服务器的最简客户端：握手、拿菜单、点单（真实源码同名类是 async 版）。"""

    def __init__(self, command):
        self.command = command
        self.proc = None
        self.tools = []
        self._id = 0

    def _rpc(self, method, params):
        """发一条 JSON-RPC 请求，读一行回包。"""
        self._id += 1
        req = {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params}
        self.proc.stdin.write(json.dumps(req) + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())


    def start(self):
        """① 握手 + ② 拿菜单：spawn 子进程，initialize 后列工具。"""
        self.proc = subprocess.Popen(self.command, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, text=True, encoding="utf-8")
        self._rpc("initialize", {"protocolVersion": "2024-11-05",
                                 "capabilities": {},
                                 "clientInfo": {"name": "learn-octop", "version": "0"}})
        self.tools = self._rpc("tools/list", {})["result"]["tools"]

    def call_tool(self, name, arguments):
        """③ 点单：按名字调用，结果取 content[0].text。"""
        result = self._rpc("tools/call", {"name": name, "arguments": arguments})
        return result["result"]["content"][0]["text"]

    def aclose(self):
        """收尸：结束服务器进程。"""
        self.proc.terminate()


def build_tool_table(builtin, plugin, server):
    """工具来源汇成一张菜单：schemas 给模型看，dispatch 供代码路由。"""
    dispatch = {}
    schemas = []
    for name, (fn, schema) in builtin.items():      # 来源一：内置 —— 第 2 章原味
        print(f"  [装配] {name} <- 内置函数（第 2 章原味）")
        dispatch[name] = fn
        schemas.append({"type": "function", "function": schema})
    for name, fn in plugin.dispatch.items():        # 来源二：插件——先掏函数抽屉
        print(f"  [装配] {name} <- 插件（进程内函数）")
        dispatch[name] = fn                         # 函数进路由表
        schemas.append({"type": "function",          # 声明进菜单（同一只手的另一只抽屉）
                        "function": plugin.schemas[name]})
    for tool in server.tools:                       # 来源三：MCP 服务器
        print(f"  [装配] {tool['name']} <- MCP 服务器（外部进程）")
        def call_tool(_name=tool["name"], **arguments):   # 默认参数定义时绑定，避开闭包陷阱
            return server.call_tool(_name, arguments)
        dispatch[tool["name"]] = call_tool
        schemas.append({"type": "function", "function": {
            "name": tool["name"],
            "description": tool.get("description", tool["name"]),
            "parameters": tool.get("inputSchema", {"type": "object"})}})
    return dispatch, schemas


def chat(messages, tools):
    """把 messages 和工具菜单发给模型，返回它的助手消息（原样，可能带 tool_calls）。"""
    body = json.dumps({"model": os.environ.get("OCTOP_LEARN_MODEL", "gpt-4o-mini"),
                       "messages": messages, "tools": tools}).encode("utf-8")
    req = urllib.request.Request(
        os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', 'not-needed')}"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["choices"][0]["message"]


def run_agent(question, dispatch, schemas, skill="", max_steps=MAX_STEPS):
    """第 2 章的四拍循环，一字未改——变的只是工具从装配层传入、技能塞进 system。"""
    messages = []
    if skill:
        messages.append({"role": "system", "content": skill})
    messages.append({"role": "user", "content": question})
    for step in range(1, max_steps + 1):
        msg = chat(messages, tools=schemas)   # 拍 1：问模型点什么单
        messages.append(msg)                  # 助手消息原样进历史
        if not msg.get("tool_calls"):         # 拍 4：不再点单 = 最终回答
            return msg.get("content") or ""
        for call in msg["tool_calls"]:        # 拍 3：分发层按名字路由
            name = call["function"]["name"]
            args = json.loads(call["function"]["arguments"] or "{}")
            print(f"[Agent] 点单：{name}({args})")
            result = dispatch[name](**args)   # 模型看不见这行背后是哪个后厨
            print(f"[Agent] 收到：{result}")
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result, ensure_ascii=False)})
    return "(已达最大步数，强制停止)"


if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit("请先设置环境变量 OPENAI_BASE_URL（本地 Ollama 为 http://localhost:11434/v1）")

    plugin_dir = Path(tempfile.mkdtemp(prefix="octop_learn_plugin_"))  # 给插件造个空文件夹
    (plugin_dir / "plugin.yaml").write_text(PLUGIN_YAML, encoding="utf-8")          # ① 名片
    (plugin_dir / "weather_plugin.py").write_text(PLUGIN_SOURCE, encoding="utf-8")  # ② 入口（名字要对上 entry）
    plugin = load_plugin(plugin_dir)                                               # ③ 装载三连

    note_dir = Path(tempfile.mkdtemp(prefix="octop_learn_notes_"))     # MCP 围栏目录
    note = note_dir / "note.txt"
    note.write_text("周四下午三点部门例会，记得带上周报。", encoding="utf-8")

    server = ManagedMCPClient(["npx", "-y",
                               "@modelcontextprotocol/server-filesystem", str(note_dir)])
    try:
        server.start()                                                 # 握手 + 拿菜单
        dispatch, schemas = build_tool_table(BUILTIN, plugin, server)  # 四路汇成一张菜单
        question = (f"现在几点了？北京今天适合跑步吗？另外读一下我的便签 "
                    f"{note}，告诉我里面写了什么。")
        answer = run_agent(question, dispatch, schemas, skill=SKILL_MD)  # 技能整本进 system
        print(f"\nAgent：{answer}")
    finally:
        server.aclose()  # finally 保证服务器进程总会被收尸
