"""ch10 —— 通道：一对方向相反的适配器，把同一个 agent 接进微信与飞书。

微信发「item_list + 用户 ID，只认纯文本」，飞书发「content JSON + open_id，
渲染 Markdown」：适配器归一化后投进同一个队列，Agent 用真实 LLM 回答，
再经出站适配按各通道能力推回。
"""

from __future__ import annotations

import json
import os
import queue
import sys
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass

# Windows 控制台默认代码页可能不是 UTF-8，教程输出统一强制 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SYSTEM_PROMPT = "你是接入多个 IM 通道的助手。回答保持简洁，100 字以内。"


@dataclass
class InboundMessage:
    """入站统一消息：任何平台的原生 payload 归一化之后都长这样。"""

    channel_type: str  # 来自哪个平台（出站凭它找到适配器）
    subject: str       # 回复目标句柄：回哪个会话、回给谁
    sender_name: str   # 展示名：平台不给就现场起一个
    text: str          # 剥掉格式后「说了什么」
    raw: dict          # 平台原始 payload 留档，排查问题用


def markdown_to_plain(md):
    """最简 Markdown -> 纯文本。教学桩：真实项目用正经解析器。"""
    lines = []
    for line in md.splitlines():
        line = line.replace("**", "").replace("`", "")
        line = line.lstrip("# ").rstrip()
        lines.append(line)
    return "\n".join(lines).strip()


class BaseChannel(ABC):
    """通道契约（真实源码同名类 octop_gateway.BaseChannel）：一进一出两个方向。"""

    kind: str = ""  # 平台标识（真实源码叫 channel_type，教学版缩写为 kind）

    @abstractmethod
    def parse_inbound(self, raw: dict) -> InboundMessage:
        """入站方向：平台原生 payload -> 统一 InboundMessage。"""

    @abstractmethod
    def _send_text(self, subject: str, text: str) -> None:
        """出站原语：把最终文本推回平台。教学里用 print 模拟，真实项目是平台 API。"""


class WeixinChannel(BaseChannel):
    """微信窗口（真实源码 channel_type = weixin）：入站 item_list，出站降级为纯文本。"""

    kind = "weixin"

    def parse_inbound(self, raw: dict) -> InboundMessage:
        text = ""
        for item in raw.get("item_list", []):
            if item.get("type") == 1:                    # 1 = 文本消息
                text = item["text_item"]["text"]
                break
        return InboundMessage(
            channel_type=self.kind,
            subject=raw["session_id"],
            sender_name=f"微信用户{raw['from_user_id']}",  # 微信只给用户 ID
            text=text.strip(),
            raw=raw,
        )

    def _send_text(self, subject: str, text: str) -> None:
        # 教学版：这个窗口不渲染 Markdown，出站降级成纯文本
        # （真实源码改成按 2000 字符切条，同样是「适配这个窗口」）
        print(f"[{self.kind}] → @{subject}（纯文本）：{markdown_to_plain(text)}")


class FeishuChannel(BaseChannel):
    """飞书窗口（真实源码 channel_type = feishu）：入站 content JSON，出站交 Markdown 给客户端渲染。"""

    kind = "feishu"

    def parse_inbound(self, raw: dict) -> InboundMessage:
        content = json.loads(raw["content"])              # 正文是 JSON 字符串
        return InboundMessage(
            channel_type=self.kind,
            subject=raw["chat_id"],
            sender_name=f"飞书用户{raw['sender']['sender_id']}",  # 真实 payload 用 sender_id
            text=markdown_to_plain(content.get("text", "")),     # 教学版入站剥一道格式
            raw=raw,
        )

    def _send_text(self, subject: str, text: str) -> None:
        # 这一侧的窗口能渲染 Markdown（源码用 post + tag=md），原样交出即可
        print(f"[{self.kind}] → @{subject}（Markdown）：\n{text}")


def chat(messages: list[dict]) -> str:
    """第 2 章模型入口的简化版：发什么历史，回什么文本（不带工具）。"""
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


SYSTEM_PROMPT = "你是一位简洁、准确的助手，用中文回答。"


def agent_worker(inbox, channels) -> None:
    """唯一的消费者：从队列逐条取消息，回答后交回来源适配器。"""
    while not inbox.empty():
        msg = inbox.get()
        print(f"[Agent] 收到来自 {msg.channel_type} 的提问（{msg.sender_name}）：{msg.text}")
        answer = chat([{"role": "system", "content": SYSTEM_PROMPT},
                       {"role": "user", "content": msg.text}])
        channel = channels[msg.channel_type]  # 出站路由：谁来的，交回谁的适配器
        channel._send_text(msg.subject, answer)


WEIXIN_RAW = {
    "from_user_id": "wxid_1001", "session_id": "wx_s_1001",
    "item_list": [{"type": 1,
                   "text_item": {"text": "北京今天适合跑步吗？"}}],
}
FEISHU_RAW = {
    "chat_id": "oc_88", "message_type": "text",
    "content": '{"text": "**跑步前**有哪些必要的热身动作？用三点总结"}',
    "sender": {"sender_id": "ou_2048"},
}


if __name__ == "__main__":
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit(
            "请先设置环境变量 OPENAI_BASE_URL（OpenAI 兼容接口地址，"
            "本地 Ollama 为 http://localhost:11434/v1）。"
        )

    channels = {}
    for c in (WeixinChannel(), FeishuChannel()):
        channels[c.kind] = c

    inbox = queue.Queue()
    # 两个窗口先后拆包归一，投进同一个队列——它们互相不知道对方存在
    inbox.put(channels["weixin"].parse_inbound(WEIXIN_RAW))
    inbox.put(channels["feishu"].parse_inbound(FEISHU_RAW))
    # agent 从唯一的队列一次排空——同一个大脑，回了两个窗口的客人
    agent_worker(inbox, channels)
    print("\n队列已排空：同一个大脑，回了两个窗口的客人。")
