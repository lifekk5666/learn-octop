<h1 align="center">读懂一座真实的 AI Agent 平台</h1>

<p align="center">
  <strong>Learn Octop · Octop 16 章源码解剖课 · 上游 <a href="https://github.com/TencentCloud/Octop">10k+ ⭐</a></strong><br>
  每个「从零写 Agent」教程都在教你搭积木；<br>
  却没人带你读一座真正建好的城。
</p>

<p align="center">
  每章：一个心智模型 → 一段可运行的极简 Python → 一次真实源码对照<br>
  <sub>专家 · 专家团 · 通道 · 知识库 · 记忆 · 定时任务 · 安全</sub>
</p>

<p align="center">
  <img src="assets/brand/social-preview.png" alt="Learn Octop：一个真实多用户 AI Agent 平台的 16 章源码解剖课" width="900">
</p>

<p align="center">
  <a href="https://lifekk5666.github.io/learn-octop/"><b>📖 在线阅读</b></a> ·
  <a href="https://github.com/lifekk5666/learn-octop">⭐ Star</a> ·
  <a href="README.en.md">English</a> ·
  <a href="https://github.com/TencentCloud/Octop">上游 Octop</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0%20%2B%20MIT-lightgrey" alt="License: CC BY-NC-SA 4.0 + MIT"></a>
  <img src="https://img.shields.io/badge/python-%E2%89%A53.10-blue" alt="Python ≥3.10">
  <img src="https://img.shields.io/badge/chapters-16-brightgreen" alt="16 chapters">
  <a href="https://github.com/lifekk5666/learn-octop/actions/workflows/ci.yml"><img src="https://github.com/lifekk5666/learn-octop/actions/workflows/ci.yml/badge.svg" alt="verify"></a>
  <a href="https://github.com/lifekk5666/learn-octop/stargazers"><img src="https://img.shields.io/github/stars/lifekk5666/learn-octop?style=social" alt="GitHub stars"></a>
</p>

---

## 这是什么

[Octop](https://github.com/TencentCloud/Octop) 是一个开源自托管的多用户、多智能体 AI 助理平台：
Web 控制台、IM 通道、知识库、技能、定时任务——上游已有 **10k+ star**。

**Learn Octop** 是它的系统性中文学习教程——不讲「怎么用」，只拆「怎么造」。
市面上「从零实现一个 Agent」的教程很多；但当你打开一个真实平台的源码——十几万行、
多租户隔离、IM 通道、专家团、记忆、定时任务——大多数教程到这里就断了。
这本书补的就是这一段：16 章，每章先建立心智模型，再用一段能跑的极简 Python 讲透机制，
最后带你去 Octop 源码里看它在这个生产环境长成了什么样。读完第 15 章，
你能亲手把这些零件拧成一只约 **300 行**的 Mini-Octop。

## 你将得到什么

- 🏙 **平台视角**——拆的是多用户 AI 平台：专家、通道、知识库、记忆、定时任务、安全，不是单 Agent demo
- 🧠 **先懂再写**——16 章，每章从「为什么需要这个机制」讲起，先图后码，不看代码也能先看懂结构
- 🏃 **真的能跑**——14 段纯标准库脚本；3 个环境变量即可直连任意 OpenAI 兼容接口（本地 Ollama 也行）
- 🔍 **有据可查**——每个机制都对照上游源码；行数、死链由 CI 校验，找不到证据就标注「教学替身」，绝不虚构
- 🎨 **离线好读**——60+ 张手绘 SVG，每个机制一张图，适合当讲义，断网也能读

## 快速开始

每个章节的完整脚本都在 `chapters/<章节>/code/`，无第三方依赖，只需 Python ≥ 3.10：

```bash
git clone https://github.com/lifekk5666/learn-octop
cd learn-octop

# 配置任意 OpenAI 兼容接口（这里用本地 Ollama 举例）
export OPENAI_BASE_URL="http://localhost:11434/v1"
export OPENAI_API_KEY="ollama"          # 本地 Ollama 可随便填
export OCTOP_LEARN_MODEL="qwen2.5:7b"

# 跑通全书的起点：第 2 章的 Agent 循环
python chapters/ch02-agent-loop/code/ch02_agent_loop.py
```

预期输出（第 2 章的真实运行记录；不同模型的措辞可能不同）：

```text
用户：北京今天适合跑步吗？

[第1步] get_weather({'city': '北京'}) -> {'city': '北京', 'weather': '晴', 'temp_c': 18, 'wind': '3级'}

Agent：北京今天晴，18°C，3级风，非常适合跑步。建议长袖速干衣，午后紫外线较强，注意防晒。
```

还没配 key？先去[第 2 章](chapters/ch02-agent-loop.md)看这次运行的完整轨迹图。

## 这本书长什么样

<p align="center">
  <img src="assets/readme-book-page.png" alt="在线站点的章节页：心智模型图与可运行代码同屏" width="900"><br>
  <sub>在线站点的章节页：一张心智模型图，接一段可运行代码，再对回上游源码。</sub>
</p>

<p align="center">
  <sub><b>它拆的是什么？</b>下面是上游 Octop 的真实控制台——对话、专家、通道、知识库、定时任务都在这里。</sub><br>
  <img src="assets/readme-dashboard.png" alt="上游 Octop 控制台实拍" width="720">
</p>

## 章节目录

| 章 | 主题 | 一句话 |
|---|---|---|
| [1](chapters/ch01-what-is-octop.md) | 认识 Octop | 四层大楼 + 四颗外脑 + 六层依赖栈，先看清整座城 |
| [2](chapters/ch02-agent-loop.md) | Agent Loop | 一个 while 循环 + 一双手——所有能力的起点 |
| [3](chapters/ch03-sessions-and-threads.md) | 会话与多用户 | 登记簿 + 流水账，让每个对话住进独立的房间 |
| [4](chapters/ch04-experts.md) | 专家 Experts | 同一模型换一张 manifest 卡，就是一位新专家 |
| [5](chapters/ch05-expert-teams.md) | 专家团 Teams | 协调者带成员，分工合干一件大活 |
| [6](chapters/ch06-subagents-and-delegation.md) | 子智能体与委派 | 一间空屋子：一张纸条进，一张纸条出 |
| [7](chapters/ch07-skills-and-plugins.md) | 技能与插件 | 装上就会、卸掉就忘的手艺，与工具接入 |
| [8](chapters/ch08-knowledge-base-rag.md) | 知识库 RAG | 切块 → 召回 → 重排 → 拼 prompt，回答有据可查 |
| [9](chapters/ch09-memory.md) | 记忆 | 模型没记性，系统给它记性：捕获、提炼、召回 |
| [10](chapters/ch10-channels.md) | 通道 | 一对方向相反的适配器，把 Agent 接进微信与飞书 |
| [11](chapters/ch11-connectors.md) | 连接器 | 把真实 HTTP API 包装成模型可调用的工具 |
| [12](chapters/ch12-automation-cron.md) | 自动化 | 定时任务精确，主动关怀讲究分寸 |
| [13](chapters/ch13-acp-protocol.md) | ACP 协议 | 智能体之间的通用插座：委派外部 Agent，也让 IDE 调用你的专家 |
| [14](chapters/ch14-multiuser-and-security.md) | 多用户与安全 | 多租户隔离、权限门与审计 |
| [15](chapters/ch15-mini-octop.md) | Mini-Octop | 把 15 章的机制拧成一个约 300 行的迷你平台 |
| [16](chapters/ch16-advanced-guide.md) | 进阶指引 | 本地启动、源码地图、贡献流程与四颗外脑仓库 |

阅读路线见[在线站点首页](https://lifekk5666.github.io/learn-octop/)。

## 适合谁

- 想从「会调 API」进阶到「能造平台」的工程师
- 正在用或二次开发 Octop、需要一张源码地图的人
- 讲 Agent 课程的讲师（每章自带图、代码与真实运行输出）

不适合：只想查「Octop 怎么用」的人（请看官方文档）；想学 LangChain 等框架用法的人——本书刻意只用标准库。

## 在线阅读

- **在线阅读**：<https://lifekk5666.github.io/learn-octop/> —— 带目录、本地搜索、暗色模式，移动端可读

## 参与贡献

错别字、失效链接、示例跑不通、机制描述与源码不符——任何规模的贡献都欢迎，
反馈与写作规范见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可与致谢

- 正文、配图与 README 文案：**CC BY-NC-SA 4.0**
- 代码片段与 `tools/` 脚本：**MIT**

这本书是对 [TencentCloud/Octop](https://github.com/TencentCloud/Octop) 的独立学习拆解，非上游官方文档；
上游平台及其贡献者创造了被解剖的这座城。上游 Octop 采用 **MIT** 许可，本书中的控制台截图
取自其公开 README，相关素材在 MIT 许可下使用（详见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)）。

---

<p align="center">
  <b>如果它帮你省下了摸源码的时间，点一颗 Star ⭐</b><br>
  <sub>让更多人找到它。</sub>
</p>
