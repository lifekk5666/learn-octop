<p align="center">
  <img src="assets/ch02-agent-loop-v2.svg" alt="Learn Octop 主视觉：Agent 循环——一切能力的起点" width="860">
</p>

<h1 align="center">Learn Octop</h1>

<p align="center">
  <strong>一个真实多用户 AI Agent 平台的 16 章解剖课。</strong><br>
  每章：一个心智模型 → 一段可运行迷你代码 → 一次真实源码对照。<br>
  不只教 Agent 怎么写，更教一个多用户平台怎么造：<br>
  专家 · 专家团 · 通道 · 知识库 · 记忆 · 定时任务 · 安全。
</p>

<p align="center">
  <a href="https://lifekk5666.github.io/learn-octop"><b>📖 在线阅读</b></a> ·
  <a href="README.en.md">English</a> ·
  <a href="https://github.com/TencentCloud/Octop">上游平台 Octop</a>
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

[Octop](https://github.com/TencentCloud/Octop) 是一个开源的多用户、多智能体自托管 AI 助理平台
（Web 控制台、IM 通道、知识库、技能、定时任务……）。

**Learn Octop** 是它的系统性中文学习教程——不是讲「怎么用」，而是拆解「怎么造」：每章先建立
心智模型，再用一段可运行的极简 Python 代码讲透一个机制，最后带你去 Octop 源码里看这个机制
在生产环境中长成了什么样。

市面上的「从零实现 Agent」教程很多；讲**一个真实多用户平台**怎么造（多租户隔离、IM 通道、
专家团协作、记忆、定时关怀、ACP 互通）的几乎没有。这就是这本书的位置。

## 为什么值得读

| | 亮点 |
|---|---|
| 🧠 | **心智模型优先**——先讲问题是什么，再讲方案，配图，最后才看代码 |
| 🏃 | **真实模型驱动**——每章示例纯标准库，直连任意 OpenAI 兼容接口（含本地 Ollama），学到的是能跑的生产思路 |
| 🔍 | **源码对证**——每个机制都对照真实 Octop 源码，工具名、字段、引语有据可查，不虚构 |
| 🎨 | **40+ 手绘 SVG**——每个机制一张图，离线可读，不看代码也能先看懂结构 |
| 🧪 | **机器校验**——章节代码可编译、行数声称一致、链接零死链，全部由 CI 校验 |
| 🐍 | **面向初学者**——纯字典与显式循环，刻意避开推导式与 lambda；每块代码上方一段白话总览 |

## 真实产品长什么样

<p align="center">
  <img src="assets/readme-dashboard.png" alt="Octop Web 控制台实测截图" width="820"><br>
  <sub>上游 Octop 的控制台实拍：对话、专家、通道、知识库、定时任务都在这里。</sub>
</p>

## 快速开始

每个章节的完整可运行脚本都已经生成好（`chapters/<章节>/code/`），无第三方依赖，只需要
Python ≥ 3.10：

```bash
git clone https://github.com/lifekk5666/learn-octop
cd learn-octop

# 配置任意 OpenAI 兼容接口（这里用本地 Ollama 举例）
export OPENAI_BASE_URL="http://localhost:11434/v1"
export OPENAI_API_KEY="ollama"
export OCTOP_LEARN_MODEL="qwen2.5:7b"

# 跑通全书的起点：第 2 章的 Agent 循环
python chapters/ch02-agent-loop/code/ch02_agent_loop.py
```

看完第 2 章，按目录一章一个机制往下读；每章都会把同一机制对回 Octop 的真实源码。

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

## 在线阅读

- **在线阅读**：<https://lifekk5666.github.io/learn-octop> —— 带目录、本地搜索、暗色模式，移动端可读

## 参与贡献

错别字、失效链接、示例跑不通、机制描述与源码不符——任何规模的贡献都欢迎，
反馈与写作规范见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可与致谢

- 正文、配图与 README 文案：**CC BY-NC-SA 4.0**（禁止商用，转载/翻译请署名并以相同方式共享）
- 代码片段与 `tools/` 脚本：**MIT**

这本书是对 [TencentCloud/Octop](https://github.com/TencentCloud/Octop) 的学习拆解；
上游平台及其贡献者创造了被解剖的这座城。上游 Octop 采用 **MIT** 许可，本书中的控制台截图
取自其公开 README，相关素材在 MIT 许可下使用（详见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)）。

本书是**非官方社区教程**，与腾讯及 Octop 官方无隶属关系；「Octop」「腾讯云」等名称与商标
归其各自权利人所有。

---

<p align="center">
  <b>如果这本教程帮你省下了摸索源码的时间，请点一个 Star ⭐</b><br>
  <sub>它会让更多人找到这本书。</sub>
</p>

<p align="center">
  <a href="https://www.star-history.com/#lifekk5666/learn-octop&Date"><img src="https://api.star-history.com/svg?repos=lifekk5666/learn-octop&type=Date" alt="Star History"></a>
</p>
