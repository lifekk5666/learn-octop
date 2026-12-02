# 参与贡献 Learn Octop

感谢你愿意让这本教程更好。Learn Octop 是社区维护的中文教程：跟着一个真实的
多用户 AI 助理平台（Octop），用 16 章、可运行的极简 Python 示例，逐层拆解
Agent 平台的内部原理。任何规模的贡献都欢迎——从改一个错别字，到修一章代码。

## 一、反馈问题：最轻的贡献

- **错别字 / 语句不通 / 图文不符**：直接提 Issue 或 PR，指出章节与位置即可。
- **失效链接**：`python tools/check_links.py` 会打印全部死链，你可以带着清单来。
- **示例跑不通**：先按 README 的「快速开始」确认环境变量（`OPENAI_BASE_URL` /
  `OPENAI_API_KEY` / `OCTOP_LEARN_MODEL`）；仍不行，请附上**章节号、完整报错、
  Python 版本**。
- **机制描述疑似与 Octop 源码不符**：这是本仓库最重视的一类反馈。请附上
  源码证据（文件路径与行号），我们核对后修正。

## 二、章节写作规范

每章固定结构（五段 + 首尾）：

1. 一行 **motto**（`> **本章 motto：…**`）；
2. **章首 SVG 主图**（`assets/chNN-*.svg`）与「本章要解决的问题」引言；
3. **场景引入**——用生活类比讲清「为什么需要这个机制」；
4. **概念详解**——配技术图拆解原理与 Octop 的工程化形态；
5. **可运行示例**——代码直接写在章节 md 里，纯标准库、真实模型驱动（任何
   OpenAI 兼容接口，含本地 Ollama）；文末附一次**真实的**典型运行；
6. **本章小结** + 上一章 / 下一章导航。

代码与讲解的约定：

- 每一块代码上方只留**一段总览**（2–4 句，这块在流程里干什么）+ 关键语法的
  半句白话；不逐句展开、不写语法课小节。
- 代码面向 Python 初学者：用显式 `for` 循环代替推导式，不用 lambda 和嵌套闭包；
  类只在本章主题就是类时保留；类型注解尽量省；只依赖标准库。
- 正文代码块拼起来必须是一个能编译的完整文件；文件骨架（docstring / import /
  UTF-8 护栏 / 常量）默认不进正文，章节里用一句「自己拼文件时补上」交代——
  除非该章明确把「文件头块」写进了正文（如第 7 章）。
- 章内「完整文件 N 行」必须与 `python tools/verify_chapters.py` 的实测一致；
  改了代码块就同步改这个数字。
- 「一次典型的运行」的输出必须来自真实执行，不允许凭空虚构。
- 凡声称「Octop 里 X 是这样工作」的句子，必须先查源码；找不到证据就用教学
  替身并显式标注（如「教学简化」「教学桩」）。

## 三、SVG 配图规范

- 全部为**手工编写的 SVG**：亮色扁平风——深蓝横幅标题条、蓝/橙/绿彩色节点、
  白色圆角卡片、底部浅灰要点条；字体 `'PingFang SC','Microsoft YaHei',sans-serif`。
- 每个机制一张图（章首主图 / 流水线 / 典型运行等），文件名以章节号开头，
  统一放 `assets/`；新增图沿用既有色板与线宽，不引入外部字体或位图。
- 文字一律用 `<text>` 直接写在图里（保证不联网也有正确排版）；复杂图在正文里
  配一句「读图：……」。
- 提交前自检：XML 能解析（`python -c "import xml.dom.minidom; …"`）、渲染后目检。

## 四、提交与验证要求

改动完成后，本地跑这三个脚本，全绿再提交：

```bash
python tools/gen_code.py --check   # chapters/*/code/ 是否与章节 md 拼装结果一致（防漂移）
python tools/check_links.py        # 死链：相对链接与图片路径
python tools/verify_chapters.py    # 拼装每章代码块 → py_compile → 核对行数声称
```

- 改了哪一章的代码块，就重跑 `verify_chapters.py` 并同步章内的行数声称。
- 改了图片或文件名，就重跑 `check_links.py`，确认 md 引用路径仍有效。
- 改了章节代码块后，运行 `python tools/gen_code.py` 重新生成 `chapters/<章>/code/`。
- CI（`.github/workflows/ci.yml`）跑的就是这三个脚本；`.github/workflows/pages.yml`
  负责构建在线阅读站并部署到 GitHub Pages。

## 五、在线阅读站

站点用 VitePress 构建，**内容源就是 `chapters/` 下的章节 md**——改章节不需要动站点代码。

```bash
npm install          # 首次
npm run docs:dev     # 本地预览（默认 http://localhost:5173）
npm run docs:build   # 构建（CI 与 Pages 部署用）
```

- 新增章节：在 `chapters/` 放 md 后，同步更新 `.vitepress/config.mts` 的侧边栏列表。
- 站点样式与导航在 `.vitepress/config.mts`；首页与英文落地页分别是 `index.md`、`en/index.md`。
- README（中/英）是仓库门面，改动同样走 PR；图放在 `assets/`，引用用相对路径。

**许可说明**：向本仓库提交贡献，即表示同意按本仓库 [`LICENSE`](LICENSE)
授权——正文、配图与 README 文案采用 CC BY-NC-SA 4.0，代码片段与 `tools/`
脚本采用 MIT。
