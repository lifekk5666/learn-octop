---
layout: home

hero:
  name: Learn Octop
  text: 一个真实多用户 AI Agent 平台的 16 章解剖课
  tagline: 每章：一个心智模型 → 一段可运行迷你代码 → 一次真实源码对照。专家 · 专家团 · 通道 · 知识库 · 记忆 · 定时任务 · 安全。
  image:
    src: /assets/ch02-agent-loop-v2.svg
    alt: Agent 循环——一切能力的起点
  actions:
    - theme: brand
      text: 从第 1 章开始
      link: /chapters/ch01-what-is-octop
    - theme: alt
      text: 先读发动机（第 2 章）
      link: /chapters/ch02-agent-loop
    - theme: alt
      text: GitHub
      link: https://github.com/lifekk5666/learn-octop

features:
  - icon: 🧠
    title: 心智模型优先
    details: 先讲问题，再讲方案，配图，最后才看代码——每章都从「为什么需要这个机制」讲起。
  - icon: 🏃
    title: 真实模型驱动
    details: 每章示例纯标准库实现，直连任意 OpenAI 兼容接口（含本地 Ollama），学到的是能跑的生产思路。
  - icon: 🔍
    title: 源码对证
    details: 每个机制都对照真实 Octop 源码拆解，工具名、字段、引语有据可查，不虚构。
  - icon: 🎨
    title: 40+ 手绘 SVG
    details: 每个机制一张图，离线可读，不看代码也能先看懂结构。
  - icon: 🧪
    title: 机器校验
    details: 章节代码可编译、行数声称一致、链接零死链——全部由 CI 校验。
  - icon: 🐍
    title: 面向初学者
    details: 纯字典与显式循环，刻意避开推导式与 lambda；每块代码上方一段白话总览。
---

## 这本书讲什么

[Octop](https://github.com/TencentCloud/Octop) 是一个开源的多用户、多智能体自托管 AI 助理平台
（Web 控制台、IM 通道、知识库、技能、定时任务……）。

**Learn Octop** 是它的系统性中文学习教程——不是讲「怎么用」，而是拆解「怎么造」：每章先建立
心智模型，再用一段可运行的极简 Python 代码讲透一个机制，最后带你去 Octop 源码里看这个机制
在生产环境中长成了什么样。

> 一个循环 + 一双手就是全部起点；专家、专家团、知识库、定时任务，都是在这个循环上一层层叠出来的。

## 阅读路线

- **顺读（推荐）**：第 2 章是全书的发动机，务必先读；之后按序推进，每章都踩在前一章的地基上。
- **按需直达**：想把城用起来 → 第 4、10、12 章；想搭协作流水线 → 第 5、6、7 章；
  想接私有数据 → 第 8、9、11 章；关心工程与安全 → 第 13、14、16 章。

[开始第 1 章 →](/chapters/ch01-what-is-octop)
