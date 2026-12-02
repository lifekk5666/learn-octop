---
layout: home

hero:
  name: Learn Octop
  text: A 16-chapter teardown of a real multi-user AI agent platform
  tagline: "Every chapter: a mental model → a runnable mini implementation → a walk through the real production codebase. Experts · teams · IM channels · knowledge base · memory · cron · security."
  image:
    src: /assets/ch02-agent-loop-v2.svg
    alt: The agent loop where everything starts
  actions:
    - theme: brand
      text: Repository (中文正文)
      link: https://github.com/lifekk5666/learn-octop
    - theme: alt
      text: Start with chapter 1
      link: /chapters/ch01-what-is-octop
    - theme: alt
      text: English README
      link: https://github.com/lifekk5666/learn-octop/blob/main/README.en.md

features:
  - icon: 🧠
    title: Mental model first
    details: Problem → solution → diagram → code. Every chapter explains why the mechanism must exist before showing how it is built.
  - icon: 🏃
    title: Runnable with a real model
    details: Stdlib-only examples wired to any OpenAI-compatible endpoint (including local Ollama).
  - icon: 🔍
    title: Traced into a real codebase
    details: Every mechanism is compared against the actual Octop source — tool names, fields and quotes are verified, never invented.
  - icon: 🎨
    title: 40+ hand-drawn SVGs
    details: One diagram per mechanism, readable offline.
  - icon: 🧪
    title: Machine-checked
    details: Chapter code compiles, claimed line counts match, zero dead links — enforced by CI.
  - icon: 🐍
    title: Beginner-friendly
    details: Plain dicts and explicit loops; no comprehensions or lambdas in the teaching code.
---

## What this is

[Octop](https://github.com/TencentCloud/Octop) is an open-source, self-hosted AI assistant platform for
multiple users and multiple agents (web console, IM channels, knowledge bases, skills, cron, and more).

**Learn Octop** is a systematic tutorial — not "how to use it", but "how it is built". The chapter
text is in Chinese (simplified); this page is the English entry point. Start with the
[English README](https://github.com/lifekk5666/learn-octop/blob/main/README.en.md), then follow the
chapters with a browser translator or wait for community translations.

The tutorial targets Python beginners too: stdlib only, explicit loops, plain dicts, one plain-language
overview per code block, and a real (not mocked) LLM behind every runnable example.
