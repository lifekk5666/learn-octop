<h1 align="center">Read a Real AI Agent Platform, Line by Line</h1>

<p align="center">
  <strong>Learn Octop · a 16-chapter source teardown of Octop · upstream <a href="https://github.com/TencentCloud/Octop">10k+ ⭐</a></strong><br>
  Every "build an agent from scratch" tutorial teaches you to stack blocks;<br>
  almost none walks you through a city that is already built.
</p>

<p align="center">
  Every chapter: a mental model → a runnable minimal Python implementation → a walk through the real source<br>
  <sub>experts · expert teams · IM channels · knowledge base · memory · cron · security</sub>
</p>

<p align="center">
  <img src="assets/brand/social-preview.png" alt="Learn Octop: a 16-chapter source teardown of a real multi-user AI agent platform" width="900">
</p>

<p align="center">
  <a href="https://lifekk5666.github.io/learn-octop/"><b>📖 Read online</b></a> ·
  <a href="https://github.com/lifekk5666/learn-octop">⭐ Star</a> ·
  <a href="README.md">中文</a> ·
  <a href="https://github.com/TencentCloud/Octop">Upstream Octop</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0%20%2B%20MIT-lightgrey" alt="License: CC BY-NC-SA 4.0 + MIT"></a>
  <img src="https://img.shields.io/badge/python-%E2%89%A53.10-blue" alt="Python ≥3.10">
  <img src="https://img.shields.io/badge/chapters-16-brightgreen" alt="16 chapters">
  <a href="https://github.com/lifekk5666/learn-octop/actions/workflows/ci.yml"><img src="https://github.com/lifekk5666/learn-octop/actions/workflows/ci.yml/badge.svg" alt="verify"></a>
  <a href="https://github.com/lifekk5666/learn-octop/stargazers"><img src="https://img.shields.io/github/stars/lifekk5666/learn-octop?style=social" alt="GitHub stars"></a>
</p>

<p align="center">
  <sub>The chapter text is written in Simplified Chinese; this README is the English entry point. An English translation is on the roadmap; the runnable code and diagrams are language-neutral.</sub>
</p>

---

## What is this

[Octop](https://github.com/TencentCloud/Octop) is an open-source, self-hosted AI assistant platform
for multiple users and multiple agents — a web console, IM channels, knowledge bases, skills, cron jobs,
and more. It has **10k+ stars** upstream.

**Learn Octop** is its systematic Chinese tutorial — not "how to use it", but "how it is built".
Plenty of tutorials teach you to build "an agent"; almost none help you read a real platform's
source — a hundred thousand lines, tenant isolation, IM channels, expert teams, memory, cron.
This book fills that gap: 16 chapters, one mechanism each — build the mental model first, then
a runnable minimal Python implementation, then a walk through the real source to see how the
mechanism grew in production. By chapter 15 you can bolt the parts back together into a ~300-line
Mini-Octop of your own.

## What you get

- 🏙 **A platform, not a demo** — experts, channels, knowledge bases, memory, cron and security; not another single-agent toy
- 🧠 **Understand before you code** — 16 chapters start from "why does this mechanism need to exist", diagram first, code last
- 🏃 **It actually runs** — 14 stdlib-only scripts; three env vars wire them to any OpenAI-compatible endpoint (local Ollama works too)
- 🔍 **Verifiable** — every mechanism is traced into the upstream source; line counts and dead links are checked by CI; anything without evidence is labeled a "teaching stand-in", never invented
- 🎨 **Reads offline** — 60+ hand-drawn SVGs, one diagram per mechanism, lecture-ready

## Quick start

Every chapter ships a complete script under `chapters/<chapter>/code/`. No third-party dependencies —
Python ≥ 3.10 is all you need:

```bash
git clone https://github.com/lifekk5666/learn-octop
cd learn-octop

# Point at any OpenAI-compatible endpoint (here: local Ollama)
export OPENAI_BASE_URL="http://localhost:11434/v1"
export OPENAI_API_KEY="ollama"          # anything works for local Ollama
export OCTOP_LEARN_MODEL="qwen2.5:7b"

# The starting point of the whole book: the agent loop (chapter 2)
python chapters/ch02-agent-loop/code/ch02_agent_loop.py
```

Expected output (the book's real run of chapter 2; the tutorial prints Chinese, and wording varies by model):

```text
用户：北京今天适合跑步吗？

[第1步] get_weather({'city': '北京'}) -> {'city': '北京', 'weather': '晴', 'temp_c': 18, 'wind': '3级'}

Agent：北京今天晴，18°C，3级风，非常适合跑步。建议长袖速干衣，午后紫外线较强，注意防晒。
```

No API key yet? Start with the [chapter 2 diagram](chapters/ch02-agent-loop.md) that traces the same run beat by beat.

## What the book looks like

<p align="center">
  <img src="assets/readme-book-page.png" alt="A chapter page from the online book: mental-model diagram and runnable code on one screen" width="900"><br>
  <sub>A chapter page from the online book: a mental-model diagram, runnable code, then the walk through the real source.</sub>
</p>

<p align="center">
  <sub><b>What is being dissected?</b> The upstream Octop console — chat, experts, channels, knowledge bases and cron in one place.</sub><br>
  <img src="assets/readme-dashboard-en.png" alt="The upstream Octop web console" width="720">
</p>

## Chapters

| # | Topic | In one line |
|---|---|---|
| [1](chapters/ch01-what-is-octop.md) | Meet Octop | four floors, four external brains, six dependency layers — see the whole city first |
| [2](chapters/ch02-agent-loop.md) | Agent Loop | one while loop plus a pair of hands — where every capability starts |
| [3](chapters/ch03-sessions-and-threads.md) | Sessions & multi-user | a registry plus an append-only ledger, so every conversation gets its own room |
| [4](chapters/ch04-experts.md) | Experts | the same model with a different manifest card is a new expert |
| [5](chapters/ch05-expert-teams.md) | Expert teams | a coordinator leading members through one big job |
| [6](chapters/ch06-subagents-and-delegation.md) | Sub-agents & delegation | an empty room: one note in, one note out |
| [7](chapters/ch07-skills-and-plugins.md) | Skills & plugins | capabilities installed, routed and revoked |
| [8](chapters/ch08-knowledge-base-rag.md) | Knowledge base / RAG | chunk → recall → rerank → prompt, so answers can be backed by evidence |
| [9](chapters/ch09-memory.md) | Memory | the system remembers what the model forgets: capture, distill, recall |
| [10](chapters/ch10-channels.md) | Channels | two adapters facing opposite directions, connecting the agent to WeChat and Feishu |
| [11](chapters/ch11-connectors.md) | Connectors | wrapping real HTTP APIs into tools the model can call |
| [12](chapters/ch12-automation-cron.md) | Automation | precise cron, plus proactive care with restraint |
| [13](chapters/ch13-acp-protocol.md) | ACP | the universal socket for agent-to-agent delegation and IDE interop |
| [14](chapters/ch14-multiuser-and-security.md) | Multi-user & security | isolation, permission gates, audit |
| [15](chapters/ch15-mini-octop.md) | Mini-Octop | all 15 chapters fused into a ~300-line mini platform |
| [16](chapters/ch16-advanced-guide.md) | Advanced guide | local setup, source map, contribution flow |

Reading routes are on the [online site home](https://lifekk5666.github.io/learn-octop/).

## Who is this for

- Engineers moving from "calling APIs" to "building a platform"
- Anyone using or extending Octop who wants a source map
- Instructors teaching agent courses (every chapter ships diagrams, code, and real run output)

Not for: people looking for an "Octop user manual" (see the official docs); people learning a
specific framework like LangChain — this book deliberately uses only the standard library.

## Read online

- **Read online**: <https://lifekk5666.github.io/learn-octop/> — navigation, local search, dark mode, mobile-friendly

## Contributing

Typos, dead links, broken examples, or mechanisms that do not match the source — contributions of
any size are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License & credits

- Prose, diagrams and README copy: **CC BY-NC-SA 4.0**
- Code snippets and `tools/`: **MIT**

This book is an independent study of [TencentCloud/Octop](https://github.com/TencentCloud/Octop),
not official upstream documentation; the upstream platform and its contributors built the very city
being dissected. Upstream Octop is **MIT**-licensed; the console screenshots in this repo are taken
from its public README and used under that license
(see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)).

---

<p align="center">
  <b>If this book saved you time digging through the source, please star the repo ⭐</b><br>
  <sub>It helps more people find it.</sub>
</p>
