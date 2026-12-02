<p align="center">
  <img src="assets/ch02-agent-loop-v2.svg" alt="Learn Octop hero: the agent loop where everything starts" width="860">
</p>

<h1 align="center">Learn Octop</h1>

<p align="center">
  <strong>A 16-chapter teardown of a real multi-user AI agent platform.</strong><br>
  Every chapter: a mental model → a runnable mini implementation → a walk through the real production codebase.<br>
  Not just "how to build an agent" — but how to build a <em>platform</em>:<br>
  experts · expert teams · IM channels · knowledge base · memory · cron · security.
</p>

<p align="center">
  <a href="https://lifekk5666.github.io/learn-octop"><b>📖 Read online</b></a> ·
  <a href="README.md">中文</a> ·
  <a href="https://github.com/TencentCloud/Octop">Upstream: Octop</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0%20%2B%20MIT-lightgrey" alt="License: CC BY-NC-SA 4.0 + MIT"></a>
  <img src="https://img.shields.io/badge/python-%E2%89%A53.10-blue" alt="Python ≥3.10">
  <img src="https://img.shields.io/badge/chapters-16-brightgreen" alt="16 chapters">
  <a href="https://github.com/lifekk5666/learn-octop/actions/workflows/ci.yml"><img src="https://github.com/lifekk5666/learn-octop/actions/workflows/ci.yml/badge.svg" alt="verify"></a>
  <a href="https://github.com/lifekk5666/learn-octop/stargazers"><img src="https://img.shields.io/github/stars/lifekk5666/learn-octop?style=social" alt="GitHub stars"></a>
</p>

<p align="center">
  <sub>The chapter text is written in Simplified Chinese; this README is the English entry point. A chapter-by-chapter English translation is on the roadmap.</sub>
</p>

---

## What is this

[Octop](https://github.com/TencentCloud/Octop) is an open-source, self-hosted AI assistant platform for
multiple users and multiple agents — a web console, IM channels, knowledge bases, skills, cron jobs,
and more.

**Learn Octop** is a systematic tutorial about Octop — not "how to use it", but "how it is built".
Every chapter builds a mental model first (problem → solution → diagram → code), ships a runnable,
stdlib-only Python example wired to a **real model** (any OpenAI-compatible endpoint, including local
Ollama), and closes by tracing the same mechanism into the real production codebase.

Plenty of tutorials teach you to build "an agent". Almost none walk through building an actual
**multi-user platform** — tenant isolation, IM channels, expert teams, memory, proactive care, ACP
interop. That is the niche this book occupies.

## Why it is worth your time

| | Highlight |
|---|---|
| 🧠 | **Mental model first** — the problem, then the solution, then a diagram, then code |
| 🏃 | **Runnable with a real model** — stdlib-only examples wired to any OpenAI-compatible endpoint (incl. local Ollama) |
| 🔍 | **Traced into the real codebase** — tool names, fields and quotes are verified against the Octop source, never invented |
| 🎨 | **40+ hand-drawn SVGs** — one diagram per mechanism, readable offline |
| 🧪 | **Machine-checked** — chapter code compiles, claimed line counts match, zero dead links; enforced by CI |
| 🐍 | **Beginner-friendly** — plain dicts and explicit loops, no comprehensions or lambdas in the teaching code |

## What the product looks like

<p align="center">
  <img src="assets/readme-dashboard-en.png" alt="Octop web console" width="820"><br>
  <sub>The upstream Octop console: chat, experts, channels, knowledge bases and cron in one place.</sub>
</p>

## Quick start

Every chapter ships a complete, generated script under `chapters/<chapter>/code/`. No third-party
dependencies — Python ≥ 3.10 is all you need:

```bash
git clone https://github.com/lifekk5666/learn-octop
cd learn-octop

# Point at any OpenAI-compatible endpoint (here: local Ollama)
export OPENAI_BASE_URL="http://localhost:11434/v1"
export OPENAI_API_KEY="ollama"
export OCTOP_LEARN_MODEL="qwen2.5:7b"

# The starting point of the whole book: the agent loop (chapter 2)
python chapters/ch02-agent-loop/code/ch02_agent_loop.py
```

Then follow the table of contents chapter by chapter; each chapter maps its mechanism back to the
real Octop source.

## Chapters

1. Meet Octop — four floors, four external brains, six dependency layers
2. Agent Loop — one while loop plus a pair of hands
3. Sessions & multi-user — a registry plus an append-only ledger
4. Experts — same model, a different manifest card
5. Expert teams — a coordinator coordinating members
6. Sub-agents & delegation — an empty room: one note in, one note out
7. Skills & plugins — capabilities installed, routed and revoked
8. Knowledge base / RAG — chunk, recall, rerank, prompt
9. Memory — the system remembers what the model forgets
10. Channels — adapters that connect the agent to WeChat and Feishu
11. Connectors — wrapping real HTTP APIs into callable tools
12. Automation — precise cron plus thoughtful proactive care
13. ACP — the universal socket for agent-to-agent and IDE interop
14. Multi-user & security — isolation, permission gates, audit
15. Mini-Octop — all 15 chapters fused into a ~300-line platform
16. Advanced guide — local setup, source map, contribution flow

## Read online

- **Read online**: <https://lifekk5666.github.io/learn-octop> — navigation, local search, dark mode, mobile-friendly

## Contributing

Typos, dead links, broken examples, or mechanisms that do not match the source — contributions of
any size are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License & credits

- Prose, diagrams and README copy: **CC BY-NC-SA 4.0** (non-commercial; share alike with attribution)
- Code snippets and `tools/`: **MIT**

This book is a study of [TencentCloud/Octop](https://github.com/TencentCloud/Octop); the upstream
platform and its contributors built the very city being dissected. Upstream Octop is **MIT**-licensed;
the console screenshots in this repo are taken from its public README and used under that license
(see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)).

This book is an **unofficial community tutorial**. It is not affiliated with Tencent or the Octop
project; the "Octop" and "Tencent Cloud" names and marks belong to their respective owners.

---

<p align="center">
  <b>If this book saved you time digging through the source, please star the repo ⭐</b><br>
  <sub>It helps more people find it.</sub>
</p>

<p align="center">
  <a href="https://www.star-history.com/#lifekk5666/learn-octop&Date"><img src="https://api.star-history.com/svg?repos=lifekk5666/learn-octop&type=Date" alt="Star History"></a>
</p>
