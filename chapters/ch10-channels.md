# 第 10 章 · 通道：接入 IM

> **本章 motto：同一个大脑，不同的窗口。**

![第 10 章主图：微信与飞书汇流入站适配器，Agent 一套循环，出站适配器分流回各窗口](../assets/ch10-channels.svg)

> **本章要解决的问题**：模型在服务器里只说「一种话」，可微信、飞书、钉钉们各说各的方言——
> 格式、字段、能力没有两家是一样的。读完本章你会明白：**让同一个 agent 同时住进所有 IM 的，
> 不是多养几个 agent，而是一对方向相反的适配器。**

---

## 10.1 场景引入：同时挂五个平台的民宿管家

想象你开了一家民宿，同时在五个平台上架了房源。微信和飞书其实是同一种东西——两个对话框：客人在里面打一句话，你回一段话，一来一回。只是同一句「北京今天适合跑步吗」，被各自的协议包了不同的一层：微信塞进 `item_list` 数组，附一串 wxid；飞书塞进一段 `content` JSON 字符串，附一串 open_id。都是中文、都是聊天，只是包装谁也不认谁。平台 C 更极端，发来一段语音加一份 PDF，连一个字都没有。

你不可能雇五个自己轮流盯消息。你雇了一位管家，和她约定：**所有平台的消息，一律先抄成同一种登记簿格式**——谁、从哪条线路来、说了什么、该回给谁；她回复时，再按各平台自己的规矩把答案誊回去。此后哪怕民宿挂到第十个平台，要培训的还是这「一进一出」两套抄写规矩——管家从没换过人，变的只是抄写规则，不是她的脑子。

还有半句要紧的：**进来求「读得懂」，出去求「发得对」。**入站可以粗糙——从哪层包装里把话抠出来就行；出站必须讲究——同一个对话框，有的客户端会把 `**加粗**` 原样显示成星号，有的能渲染成粗体，还有的只肯收一张卡片。所以「发得对」不是换个格式发，而是按目标窗口的显示能力改写法。LLM agent 就是那位管家的脑子；把「各说各话」抄成「一种格式」、再誊回去的那双手，就是本章的主角——通道（Channel）。

## 10.2 概念详解：一对方向相反的适配器

把管家的流程画出来，就是通道的全部骨架——一条五站流水线，首尾各站一个适配器，方向相反：

![第 10 章五站流水线：入站归一化，Agent 一套循环，出站按窗口显示能力改写](../assets/ch10-pipeline.svg)

读图：**入站和出站不是同一条路的往返**。入站是一场「汇流」——千奇百怪的包装全部拆开、收拢成一种；出站是一场「分流」——统一的回答再按各窗口的显示能力改写。两边各有一套规矩，原因不是平台是不同物种，而是**每个窗口的包装格式、显示能力、发送约束都不一样**：

| | 入站 | 出站 |
|---|---|---|
| 目标 | 读得懂：从哪种包装里都能把话拆出来 | 发得对：按窗口的显示能力改写 |
| 典型形态 | `item_list`+用户 ID（微信）、`content` JSON+open_id（飞书）、语音、文件 | 不渲染 Markdown 的（微信）、能渲染富文本的（飞书）、只收卡片的 |
| 犯错的代价 | 顶多答非所问 | 记号原样露出、排版塌成乱码，或直接发送失败 |

同一个对话框，两家窗口；一段回答，两种写法——这就是适配器存在的全部理由。

**归一化之后**，无论消息来自哪家平台，内部格式都长一个样（下表是教学版的五栏视图；真实源码的字段更细，见 10.3 第 1 步的对照）：

| 字段 | 装什么 | 类比 |
|---|---|---|
| channel_type | 消息从哪个通道来，出站凭它找到适配器 | 来电线路号 |
| subject | 回复目标句柄：回哪个会话、回给谁 | 回拨号码 |
| sender_name | 谁在说话——平台不给就现场起一个 | 访客胸牌 |
| text | 剥掉格式后「说了什么」 | 登记簿的正文栏 |
| raw | 平台私有杂项留档 | 备注栏 |

agent 拿到的永远只有这张「登记簿」。新接一个平台，写的是新的适配器，agent 的循环一行不改。

### 真上线时，Octop 多备了哪几件东西

上面那对适配器，在 Octop 里不是几行演示代码，而是一个独立的包：**octop-gateway**。可以把它想成民宿的「前台部」——管家还是那一个，门铃却有十种。真上线时，比教学版多备了几件家什，每件都只为解决一个具体麻烦：

- **接一个新平台，要写多少代码？**——只填一张表。这张表叫 **BaseChannel**：进门的格子填 `parse_inbound`（把平台发来的原始数据翻成统一消息），出门的格子填三个推送方法——`_send_text` 发文字、`_send_media` 发图片和文件、`_send_content` 发图文混排的内容，每个都要带上「回给谁」的句柄 `ChannelSubject`；再补 `start` / `stop` 两个开关，管连接的上线与下线。本章为了把方向讲清楚，只留了「进一个、出一个」，参数也做了简化。
- **一条消息里又有图又有语音怎么办？**——先拆成统一的「零件」。**ContentPart** 把内容分成五种：文字、图片、视频、音频、文件，一条消息就是这些零件的任意拼装。图片的字节是内嵌在消息里、躺在本地缓存、还是只给了一个链接，统一交给 `load_media_bytes` 去取——上层只管「要这张图」，不必关心图从哪来。
- **消息该给哪个大脑？回复又该送到哪？**——消息上带两个「地址」。`tenant_id` 是**收件 agent 的门牌号**（一个 ULID），网关照它把消息投给对应的大脑；`ChannelSubject` 是**回信地址**（私聊的人、群会话、webhook 地址），第一条消息进来时自动记下，之后定时任务、主动推送都靠翻这本地址簿找人。
- **回答很长、用户等不及怎么办？**——不是憋完整段再发，而是边想边发。处理器把过程拆成一串 **MessageEvent**：流式冒出的字、思考过程、「正在输入」、工具开始与结束、回答完成；适配器按平台脾气投递——能逐字上屏的就逐字发，只能整条收的就攒好再发。另外两个小零件兜底：防抖器把用户连发的几条并成一个问题，限流器守住平台的发送频率，别把人家接口刷爆。
- **要支持多少平台？**——内置十种（discord、飞书、钉钉、QQ、企业微信、微信、元宝、小艺、MQTT、Telegram），装个插件还能再加。平台能力不够就自动降级：比如 Telegram 不支持 Markdown，适配器先转成 HTML；一条太长就按 4000 字符平衡切开；实在不行退回纯文本。

### 消息怎么送上门：微信长轮询，飞书 WebSocket

前面家什清单里的 `start` / `stop` 开关「管连接的上线与下线」——那对开关背后就是「接入」本身。适配器只管拆包和发送，可消息得先**送上门**才有得拆。送信的姿势，微信和飞书各选了一种，恰好是 IM 接入的两大流派；好消息是，两种都不要求你的电脑有公网 IP——家用网络就能跑机器人。

把这张「送信路线图」放在最前面——建议先看图，再读两侧的细节：

![第 10 章接入方式：微信长轮询与飞书 WebSocket，两条路线汇进同一个 parse_inbound](../assets/ch10-access.svg)

读图：左右两张小图各画一条「送信路线」。微信那侧是一个循环的电话：问（带上游标）→ 服务器举着不放 → 返回 msgs + 新游标 → 回存游标接着问；飞书那侧是一次建成的专线：`app_id` + `app_secret` 握手后，服务器随时顺着专线推事件，SDK 回调收件。两条路的最后一格都是 `parse_inbound`——接入方式不同，登记簿相同。

**微信选长轮询（long polling）**：想象你不停给前台打电话问「有新消息吗」，但前台接起电话不放，一直举着，直到真有消息（或举满 35 秒）才应答。Octop 的微信通道对接的是微信 iLink 机器人 API（`ilinkai.weixin.qq.com`）的 `getUpdates` 接口，凭证是一枚 `token`（配置里就是 `{token, bot_uin}`，首次要扫码建立会话；会话过期后源码会暂停五分钟、提示重新扫码）。把它的收信循环抄成小白版，就是下面这个形状——真实源码是异步写法、每个账号一个后台循环，这里换成普通 `while`，`get_updates` 也换成假桩，重点看循环本身。语法上只有两样：`while True` 是死循环，机器人下线时才被叫停；`cursor` 相当于书签，记「读到哪条」。

```python 参考
TOKEN = "ilink-bot-token"   # iLink 凭证：配置里就是 {token, bot_uin} 一枚令牌
cursor = ""                 # 游标：上次读到哪条（真实源码叫 get_updates_buf）

def get_updates(token, cursor):
    """教学假桩。真实源码向 ilinkai.weixin.qq.com 发一次 HTTPS 请求，
    服务器举着应答不放，直到有新消息或满 35 秒才返回。"""
    if cursor == "":
        return {"msgs": [WEIXIN_RAW], "buf": "m7"}    # 首轮：交出攒着的那条
    return {"msgs": [], "buf": cursor}                # 超时无新消息：空手而归

while True:                 # 真实源码 _poll_loop：每个账号一个后台循环
    resp = get_updates(TOKEN, cursor)
    cursor = resp["buf"]    # 服务器告诉你读到哪了，下一轮原样带上
    for raw in resp["msgs"]:                     # 这轮等到的消息，0 条就空转
        inbox.put(channel.parse_inbound(raw))    # channel 是 10.3 的 WeixinChannel
```

三个细节值得多看一眼。第一，循环的绝大多数时间都停在 `get_updates` 那一行——因为服务器替你「举着电话」，所以既准实时、又不用高频刷接口；第二，`cursor` 必须回存，否则每轮都从第一条重读，消息会被重复处理；第三，会话过期（错误码 -14）时源码会暂停并要求重新扫码，这是微信通道偶发「掉线」的根源。拆出来的 `raw` 照旧交 `parse_inbound`——**接入换了姿势，登记簿一格没变。**

**飞书选 WebSocket 长连接**：先拿应用的 `app_id` + `app_secret` 跟飞书建一条双向「专线」，之后飞书服务器有消息就顺着专线主动推给你。源码用官方 SDK `lark-oapi`（`pip install lark-oapi`），它把守专线、断线重连全包了，你的代码只剩一个**回调函数**——「把电话号码留给服务器」：先写好「来消息时执行谁」，再把函数名注册给 SDK。真实回调 `_on_message_event` 里还多做三件小事：跳过别的机器人发的消息、按 `message_id` 去重、给消息盖一个「正在输入」回应，然后整理出 `chat_id` / `content` / `sender` 等字段交给后续管线拆包。

```python 参考
import lark_oapi as lark

def on_message(data):
    """飞书一有消息，SDK 就顺着 WebSocket 专线把事件推进这个函数。"""
    raw = {"chat_id": ..., "content": ..., "sender": {...}}   # ... = 教学省略
    inbox.put(channel.parse_inbound(raw))    # channel 是 10.3 的 FeishuChannel

handler = (lark.EventDispatcherHandler.builder("", "")       # WebSocket 模式传空串
           .register_p2_im_message_receive_v1(on_message)    # 注册「收到消息」事件回调
           .build())
client = lark.ws.Client(APP_ID, APP_SECRET, event_handler=handler)
client.start()   # 这一行不再返回：SDK 在后台守专线，断线自动重连
```

两条路线殊途同归：长轮询是「你一直打电话问」，WebSocket 是「先拉专线等对方喊」——都把远方服务器的新消息变成进程里的一次函数调用，最后都汇进同一个 `parse_inbound`。10.3 的可运行文件把这层省掉了（消息已经躺在队列里），正好让我们只看翻译本身。

本章只演这条链路的骨架：进门 `parse_inbound`，出门 `_send_text`（三个推送方法里最常用的那个）。事件流、多部件内容，都是往上叠的进阶形态。但不管哪条通道，**拆开外壳，里面跑的还是第 2 章那个 while 循环。**

最后说清一个容易搞混的边界：**控制台和网页聊天，走的也是 BaseChannel**，只不过它的「平台」就是浏览器。Octop 里 `WebSocketChannel`、`CliChannel` 同样继承 `BaseChannel`，和微信、飞书一起注册进同一个 `ChannelManager`，共用同一本会话登记簿——差别只在传输方式：IM 通道对接外部平台接口，网页端用 WebSocket 把同一批 `MessageEvent` 推给浏览器。所以「一对适配器」不只服务 IM；想让网页端也有「逐字上屏」，直接复用这套事件流就行，不用另造一套协议。

## 10.3 可运行示例：微信 + 飞书，一对适配器

完整文件 163 行，纯标准库、无第三方依赖（文件头的 import 与 UTF-8 护栏在正文中省略，自己拼文件时补上即可）。它模拟微信与飞书各发来一条包装迥异的消息：各自的适配器拆包归一后投进同一个队列，agent 逐条取出、用真实 LLM 回答，再由出站适配按目标窗口的显示能力改写后推回。本节把它拆成五步——每步先说清「这一步在干什么」，再贴对应的代码；文末附一次典型运行。

### 第 1 步 · 登记簿：所有平台共用的统一消息

先看登记簿：所有平台的消息进了这扇门，都要抄成同一张表——教学版 `InboundMessage` 只保留五栏，抓住「谁、从哪来、说了什么、回给谁、原始凭据」这五件事。`@dataclass` 是装饰器，自动生成初始化方法，创建时按字段名填表即可；`channel_type` 是出站路由的钥匙，`raw` 留原始 payload 备查。

> 真实源码的 `InboundMessage`（Pydantic 模型）字段更多、也更细：`channel_id`、`tenant_id`、`channel_subject: ChannelSubject`、`channel_session_id`、`content: list[ContentPart]`、`group_context`、`metadata`、`timestamp`，正文是从 `content` 里派生的 `text` 属性。教学版把 `subject` / `sender_name` / `text` / `raw` 压成四个直接字段，是为了一眼看清「归一化」这件事；真实的多部件正文见 10.2 的 ContentPart。

```python
@dataclass
class InboundMessage:
    """入站统一消息：任何平台的原生 payload 归一化之后都长这样。"""

    channel_type: str  # 来自哪个平台（出站凭它找到适配器）
    subject: str       # 回复目标句柄：回哪个会话、回给谁
    sender_name: str   # 展示名：平台不给就现场起一个
    text: str          # 剥掉格式后「说了什么」
    raw: dict          # 平台原始 payload 留档，排查问题用
```

两个平台字段名完全不同？没关系，后面所有代码只认这五栏——汇流的第一步，是先有一张统一的表。

### 第 2 步 · 一对方向相反的适配器

先看两个平台共用的工具函数：模型爱输出 Markdown，可微信这类窗口不渲染它，`**加粗**` 会原样显示成一串星号，所以出站前要抹平成纯文本。这个小桩按行把加粗、反引号、行首 `#` 去掉。`def` 定义函数；`md.splitlines()` 按换行切成一行行，`for` 循环逐行处理，`replace` 删记号，最后 `"\n".join(...)` 再拼回一整段。真实项目用正经解析器，教学几行够用。

```python
def markdown_to_plain(md):
    """最简 Markdown -> 纯文本。教学桩：真实项目用正经解析器。"""
    lines = []
    for line in md.splitlines():
        line = line.replace("**", "").replace("`", "")
        line = line.lstrip("# ").rstrip()
        lines.append(line)
    return "\n".join(lines).strip()
```

它是本章唯一被两个方向共用的道具：入站用它把正文统一成纯文本（agent 只读一种格式），出站用它把 Markdown 降级给不渲染的窗口（微信）——同一个函数，两个方向都在做「抹掉记号」这一件事。

接着是通道契约 `BaseChannel`：只立规矩、不写实现——入站 `parse_inbound`，出站 `_send_text`，各挂一个 `@abstractmethod`。这种抽象方法只声明不实现，子类少填一个，Python 直接报错；方法第一个参数 `self` 指对象自己，`self.kind` 就是本对象的平台名。

```python
class BaseChannel(ABC):
    """通道契约（真实源码同名类 octop_gateway.BaseChannel）：一进一出两个方向。"""

    kind: str = ""  # 平台标识（真实源码叫 channel_type，教学版缩写为 kind）

    @abstractmethod
    def parse_inbound(self, raw: dict) -> InboundMessage:
        """入站方向：平台原生 payload -> 统一 InboundMessage。"""

    @abstractmethod
    def _send_text(self, subject: str, text: str) -> None:
        """出站原语：把最终文本推回平台。教学里用 print 模拟，真实项目是平台 API。"""
```

真实源码里这套契约更完整：方法名同为 `parse_inbound` / `_send_text`，但都是异步的（`async def`），收的是 `ChannelSubject` 对象而非裸字符串，另外还有 `start` / `stop` 生命周期与 `_send_media` / `_send_content` 两个兄弟原语。教学版只取同步的「一进一出」，把 `ChannelSubject` 简化成字符串，先立住方向感。

先看微信这个窗口：入站是 iLink 的 `item_list`，文本藏在 `type == 1` 的 `text_item.text`；用户只有 `from_user_id` 与 `session_id`，没有昵称，展示名就得现场拼。`raw.get("item_list", [])` 是「取不到就给空列表」的安全写法。

出站要迁就微信客户端的两个实际限制：**不渲染 Markdown**，以及**单条消息有长度上限**。真实微信通道处理的是后者——把长回答按上限切条发送（`split_weixin_text`，默认 2000 字符、按段落/行/空格断句），正文并不剥记号；教学版为了把「显示能力」这一维演出来，改成剥 Markdown。两件事服务同一条原则：**同一段回答，要改写成这个窗口收得住、显示得对的样子。**

```python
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
```

入站把 `item_list` 翻成正文（真实源码还处理图片、文件、语音：图片/文件只拿加密 CDN 参数，真正的下载解密发生在预处理阶段）；出站把同一段回答改写成这个窗口显示得了的样子——教学版用剥 Markdown 演示这条原则。

飞书是另一个窗口，同样是「一句话被包了一层」，只是包装形状不同：入站正文塞在 `content` 这个 JSON 字符串里（真实源码还要按 `message_type` 区分 text / post 富文本 / image / file / audio 等），先 `json.loads` 变回字典；身份只给 `sender.sender_id`（里面装的是 open_id 值），现场拼一个展示名。

出站是同一个思路的另一半：这个窗口能渲染富文本，所以真实源码用 `msg_type="post"` + `tag="md"` 把回答直接交给飞书客户端渲染，正文的 Markdown 原样保留，只在代码块前补一个换行防止粘连（`_build_post_content` 里那行 `re.sub`）。于是两家的差别不是「一种纯文本、一种 Markdown」这种物种之分——**回答是同一段回答，只是微信窗口显示不了 Markdown，飞书窗口显示得了**。教学版在两边入站都剥一道格式，是为了让「读得懂」这条线对齐；真实源码入站保留原文、不剥记号。

```python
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
```

同一个问题，两个窗口拿到的是同一段回答，只是「衣服」不同——而 agent 毫不知情。两个子类差在两处：**包装怎么拆**（`item_list` 还是 `content` JSON）、**显示能力怎么迁就**（降级成纯文本，还是原样交给客户端渲染）。它们不是两种通道，而是同一个对话框的两家客户端；正因为包装和显示各有一套规矩，适配器才要在入站、出站各翻译一次。

### 第 3 步 · 模型入口 chat()

这一步没有新东西：`chat()` 是第 2 章那个模型入口的简化版——去掉工具、直接返回文本，只保留「收一份 messages 历史、调 OpenAI 兼容接口、回一段文本」这三件事。`json.dumps` 把字典转成 JSON 文本、`encode` 转字节；`with ... as resp` 保证连接用完自动关；`os.environ.get` 读环境变量、没配就用默认值。

```python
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
```

它是整条链路里唯一一次真正出网的调用，其余所有代码都在本进程里翻格式、排队列。不管消息从哪个平台来，到 `chat()` 眼里都是同一种 OpenAI 格式——平台差异在到达它之前，已经被适配器消化完了。通道章不碰模型入口，碰的是入口两侧的翻译。

### 第 4 步 · Agent 循环：唯一的队列，同一个大脑

本章主角戏份：从唯一队列取消息、问模型、把回答交回来源适配器。先补上模型要用的一句系统提示——没有它，模型会拿着「北京今天适合跑步吗」这种问题自由发挥。`inbox.get()` 取出的是统一登记簿；`channels[msg.channel_type]` 按线路号查出站路由——谁来的，交回谁。

```python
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
```

回答自己没带「回给哪个平台」，路由信息一直跟着登记簿走。agent 从头到尾不知道「平台」长什么样：新接一个平台，这几行一个字都不用改。

### 第 5 步 · 两个窗口的原生消息与入口

舞台搭好了，演员进场：两段原生 payload 装的是同一种东西——一句话加一个发送者，只是字段名与套法完全不同。微信给 `from_user_id/session_id/item_list`，飞书给 `chat_id/content/sender.sender_id`；拆包这一步，就是承认「同一句话，两家窗口包得不一样」。`if __name__ == "__main__":` 下面的代码只在直接运行本文件时执行；`sys.exit` 是打印提示并退场，`channels[c.kind] = c` 按通道标识编花名册，`queue.Queue()` 是汇流口。

```python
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
```

入口做四件事：验环境、编花名册、汇流、排空。注意这里没有并发——先把两条消息都归一化入队，agent 再一次取完；真实工程的「同时在线」由 Octop Gateway 的异步管线处理（10.2 说的那条事件流），本例刻意省掉；消息如何从微信、飞书「送上门」，见 10.2 的接入小节。

以上五步按正文顺序放进一个文件（文件头补上 import 与 UTF-8 护栏）、保存为 `ch10_channel.py`；配好 `OPENAI_BASE_URL`（OpenAI 兼容接口地址，本地 Ollama 例如 `http://localhost:11434/v1`）、`OPENAI_API_KEY`（本地 Ollama 可随便填）、`OCTOP_LEARN_MODEL`（模型名，Ollama 例如 `qwen2.5:7b`）三个环境变量，再执行 `python ch10_channel.py` 即可运行。

### 一次典型的运行

（回答内容以模型实际输出为准）

```text
[Agent] 收到来自 weixin 的提问（微信用户wxid_1001）：北京今天适合跑步吗？
[weixin] → @wx_s_1001（纯文本）：今天北京晴，18°C 左右，3 级风，适合跑步，建议午后去。
[Agent] 收到来自 feishu 的提问（飞书用户ou_2048）：跑步前有哪些必要的热身动作？用三点总结
[feishu] → @oc_88（Markdown）：
**1. 动态拉伸**：原地小跑加摆臂，把心率拉起来……
**2. 关节激活**：髋、膝、踝各转几圈……
**3. 慢跑热身**：配速跑 800 米再上强度……

队列已排空：同一个大脑，回了两个窗口的客人。
```

把这次运行画成图——建议先看图，再回头读代码：

![第 10 章典型运行：两个窗口，两套包装，同一个大脑](../assets/ch10-typical-run.svg)

观察这两条消息的完整旅程：入站是两套拆包，agent 处理一模一样，出站又是两套显示规则——这些差异全部关在适配器里，大脑始终只有一套。试试新写一个 `TelegramChannel`（源码内置 Markdown→HTML 转换加 4000 字符平衡切分），或给飞书补一个卡片出站（`_send_content` 的简化版）：agent 循环一行不用改，**新通道就是新适配器。**

## 10.4 本章小结

- 通道 = 一对方向相反的适配器：入站把平台方言归一成统一内部消息，出站把回答改写成目标窗口显示得了的样子。
- 微信与飞书本质是同一种东西——IM 对话框；差的是**包装格式**（`item_list` vs `content` JSON）和**显示能力**（不渲染 vs 可渲染 Markdown），所以入站、出站各要翻译一次。
- 入站求「读得懂」，出站求「发得对」；「发得对」= 迁就目标客户端的渲染能力与发送约束（长度、卡片、纯文本）。
- agent 只面对统一格式和唯一的队列：新接一个平台 = 新写一个适配器，大脑一行不改。
- 真上线时这些都装在 octop-gateway 里：BaseChannel 规定「进一个 `parse_inbound`、出三个推送方法、外加 `start` / `stop` 开关」；ContentPart 把内容拆成五种零件；`tenant_id` 决定消息投给哪个 agent，ChannelSubject 记住回信地址；MessageEvent 把「边想边发」拆成一串事件；内置十种通道，装插件还能再加。
- 本章拿微信与飞书当一对真实例子：微信入站 `item_list`、出站降级纯文本（真实源码按 2000 字符切条）；飞书入站 `content` JSON、出站 `post + tag=md` 交给客户端渲染。控制台 / 网页 / CLI 同样实现 BaseChannel（`WebSocketChannel` / `CliChannel`），区别只在传输层是 WebSocket / 终端，不是另立一套协议。
- 接入本身分两大流派，且都不需要公网 IP：微信走 iLink 的 `getUpdates` 长轮询（一枚 `token`、扫码建会话，服务器「举着电话」等消息到了才应答），飞书走 `lark-oapi` 的 WebSocket 长连接（`app_id` + `app_secret`，SDK 守专线、断线自动重连）——两条路最后都汇进同一个 `parse_inbound`。
- 接入 IM 说到底就是「同一个大脑，不同的窗口」：窗口再多，变的只是边界上的适配层。

---

> **上一章**：[第 9 章 · 记忆](ch09-memory.md)
> **下一章**：[第 11 章 · 连接器 Connectors](ch11-connectors.md)
