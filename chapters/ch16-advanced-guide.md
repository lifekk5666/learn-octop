# 第 16 章 · 进阶指引

> **本章 motto：教程到此为止，源码从此开始。**

![第 16 章主图：从装依赖到第一个专家的五步](../assets/ch16-advanced-guide.svg)

> **本章要解决的问题**：十五章读下来，所有概念都装进了脑子——但教程里的代码是「脱水」的，
> 真正的 Octop 你还没亲手跑过、亲眼读过。**怎么在自己机器上把真的 Octop 跑起来？
> 打开仓库后从哪里读起？想改代码、提 PR 要守什么规矩？**
> 读完本章你会拿到一张源码航海图：启动命令、目录地图、贡献流程，三样齐备——教程到此为止，源码从此开始。

---

## 16.1 场景引入：结业典礼上的三件行李

想象你跟了一位导游整整十五章。他带你逛了一座城：先站在高处看清四层大楼和四颗外脑，再一条街一条街地走进去——专家怎么注册、循环怎么转、闸门怎么拦、记忆怎么存；每到一条街，他都把门打开，把最关键的十个文件摊开给你看，讲完再把门轻轻带上。今天旅行结束，他在城门口递给你三样东西：**一把钥匙**——启动命令，城不再是图上的示意图，几条命令敲下去，它就在**你自己的机器**上活着；**一张地图**——`src/octop` 的目录地图，哪条街在哪个目录、负责什么，打开编辑器一眼定位；**一本城规**——`AGENTS.md` 与 `CONTRIBUTING.md`，想在这座城里盖房子（改代码），先得懂规矩。

注意两件事：导游能替你讲解，不能替你居住——概念读懂只是第一步，跑起来、读进去、改出来，每一步都得自己迈；城市一直在生长——教程是某一刻的快照，源码永远最新，所以本章给你的是渔法，不是鱼获：教你「怎么自己找到答案」，而不是再替你找一遍。

在软件工程里，这个转身有个名字：从「会用的人」变成「读得懂源码、提得出 PR 的人」。本章就是你的结业礼包。

## 16.2 概念详解：从装依赖到第一个专家的五步

教程里的示例代码为了看清骨架，砍掉了所有工程包装。真的 Octop 是一个完整平台：后端、控制台、CLI、数据库、迁移、测试一个不少。好消息是，让它在本地活起来只有五步——就是章首主图上那条链。

读图：每一步的产出都是下一步的输入——依赖装好服务才起得来，服务起来控制台才有得开，控制台开了才能配模型，模型配好专家才会说话。唯一可能卡住的是第 4 步：没有模型，前四步只是空转的市政系统。

**五步各自在做什么：**

| 步骤 | 命令 | 它替你做了什么 |
|---|---|---|
| 1. 装依赖 | `git clone` 后 `make install` | uv 创建虚拟环境并同步全部依赖；没有 uv 时退回 `pip install -e ".[dev]"` |
| 2. 起服务 | `octop run`（源码里用 `uv run octop run` 或 `make dev`） | 单进程拉起 FastAPI + 控制台 + CLI + 定时任务；首次启动引导初始化 `~/.octop/` |
| 3. 开控制台 | 浏览器打开 `http://127.0.0.1:8088` | React 控制台：对话、专家、通道、定时任务、知识库都在这里 |
| 4. 配模型 | 控制台里按专家配供应商 | 任何 OpenAI 兼容接口都行，本地 Ollama 也可以——和第 2 章的 `OPENAI_BASE_URL` 是同一件事 |
| 5. 建第一个专家 | 控制台「专家 → 新建」 | 独立工作区 + 人格 + 系统提示词——第 4 章的概念在生产代码里落地 |

### Octop 的工程化形态总览

服务跑起来之后，你得到的是什么？纯概念层面一句话：**一个 wheel 装下的单进程平台**。

```text
OctopServer（单进程，无外部消息队列与中间件）
 ├─ 数据库              SQLite（默认）/ PostgreSQL —— 全平台唯一账本
 ├─ FastAPI + 控制台     HTTP 接口 + React 前端
 ├─ AgentManager        专家注册表：每位专家一条 Agent 循环（第 2 章）
 ├─ ChannelManager       IM 通道桥（octop-gateway，第 10 章）
 └─ CronManager          定时任务（APScheduler，第 12 章）
```

（`AgentManager` 在本仓库 `src/octop/infra/agents/manager.py`，内部持有外脑仓库的 `HarnessAgentManager`——本仓库负责接线，外脑负责专业。）

三条最值得记住的工程取舍，每条只回答一个问题：

- **为什么一个包就能跑？**——**单 wheel 发布**：后端、前端构建产物、CLI 同包发布——`pip install octop` 即得完整平台，这正是自托管要的「一个包跑起来」。
- **发动机为什么不在本仓库？**——**外脑是独立仓库**：Agent 循环（octop-harness）、IM 协议（octop-gateway）、记忆（octop-memory）、浏览器（octop-browser）各自成库、各自发版；Octop 本仓库只负责把用户、数据库、HTTP、CLI、控制台「接线」——第 1 章说的「城管规矩，外脑管专业」，在仓库结构上就是这样落的。
- **重启之后东西都还在吗？**——**重启即重建**：进程内存里只放现场，账本全在数据库——重启后按账本把专家、通道、定时任务一件件恢复回来。教程各章反复出现的持久化思想，生产代码里就是这一条。

## 16.3 本地跑起来与源码地图

### 把源码跑起来（真实命令）

前置条件：Python 3.12+、Node.js 18+（只跑后端可以不装）、[uv](https://docs.astral.sh/uv/)（推荐）。

```bash
git clone https://github.com/TencentCloud/Octop.git octop
cd octop

make install          # 装依赖：uv sync（无 uv 时 pip install -e ".[dev]"）
make dev-backend      # 只起后端：等价于 uv run octop run
make dev              # 前后端一起跑：Vite 热更新 + octop run

# 质量门槛（提交前必须全绿，pre-commit 钩子会强制执行）
make all              # format-all + lint + typecheck + test
uv run pytest -m "not live"   # 只想跑测试时
```

首次启动会引导你在 `~/.octop/` 下建库、设管理员；浏览器打开 `http://127.0.0.1:8088` 进控制台。顺带记住 `AGENTS.md` 里的一条铁律：**永远 `uv run pytest`，不要裸 `pytest`**——uv 才能保证你跑在和 CI 完全一致的环境里。

### src/octop 目录地图

顶层先看骨架——四层大楼在这里长成了目录：

| 目录 | 一句话 |
|---|---|
| `config.py` | 从环境变量读出 `OctopConfig`——全平台的总开关面板 |
| `launch.py` | 组装根：把 OctopServer、FastAPI、uvicorn 接在一起，`octop run` 从这里点火 |
| `api/` | HTTP 门面：路由、JWT 中间件、SSE 流式响应——只做校验转发，不写业务规则 |
| `cli/` | 终端入口：Click 命令；离线直接写库，需要运行时就临时拉起一个 OctopServer |
| `i18n/` | 服务端文案包：zh/en 两份 JSON + `tr()`，说给用户听的每句话都从这里取 |
| `dashboard/` | 前端构建产物（SPA）——**不要手改**，源码在仓库根的 `dashboard/` |
| `infra/` | 全部业务街区，往下看 |

`infra/` 是这座城的所有街区（下表择要，另有 `agent_mcp` / `cloud` / `crypto` / `migration` 等街区，完整清单以仓库为准），每条一句话：

| 街区 | 一句话 |
|---|---|
| `infra/agents/` | 专家的家：注册表 `manager.py`、专家库、插件、人格、团队、记忆接线（第 4–6 章） |
| `infra/gateway/` | IM 入站管线：消息归一、线程、斜杠命令（第 3、10 章） |
| `infra/cron/` | 定时任务：调度、触发器、投递（第 12 章） |
| `infra/db/` | 控制面数据库：连接池、迁移脚本、每表一个 repo |
| `infra/knowledge/` | 知识库引擎：切块、向量、引用（第 8 章） |
| `infra/connectors/` | 连接器：OAuth 目录、MCP 网关、凭据加密（第 11 章） |
| `infra/skills/` | 技能包安装与 SkillHub 市场客户端（第 7 章） |
| `infra/users/` | 用户、角色、密码、权限点（第 3、14 章） |
| `infra/auth/` | 登录方式：LDAP、SSO、MFA、验证码 |
| `infra/setup/` | 首次启动：向导令牌、TLS 证书、系统服务安装 |
| `infra/backend/` | 工作区存储后端：本地目录 / Docker 沙箱 / PostgreSQL / COS·S3 |
| `infra/control/` | 远程操控面：浏览器、桌面、移动端 |
| `infra/history/` | 会话存档：消息轨迹与投影 |
| `infra/backup/` | 备份与恢复：快照、工作区归档 |
| `infra/market/` | 专家 / 插件市场的客户端 |
| `infra/bridge/` | 云端协作：连接另一实例的隧道与对端认证 |
| `infra/voice/` | 语音：TTS 适配与实时会话 |
| `infra/proactive/` | 主动关怀：到点主动找用户的调度 |
| `infra/errors.py` / `infra/metrics.py` | 全平台共享的异常类型 / 进程内计数器 |
| `infra/server.py` | `OctopServer.start()`：把上面所有单例接成一台服务器 |

读图的钥匙还是那句话：**依赖单向向内**——`api/`、`cli/` 调 `infra/`，`infra/` 只许依赖 `utils/`、`db/`、同级 `infra/` 子包和 `config` / `errors` / `metrics`，永远不许反过来摸 `api/`、`cli/`、`launch.py`。这条纪律在 `AGENTS.md` §5 里写成了硬性禁令，迷路时先想「它在哪一层」。

### 想改代码？先读城规

`AGENTS.md` 与 `CONTRIBUTING.md` 是这座城的城规。摘最重要的几条：

- **依赖单向向内**：`dashboard → api → infra → utils/db`；`infra/` 永远不许 import `api/`、`cli/` 或 `launch.py`。
- **行为属于库就改库**：Agent 循环在 octop-harness、IM 协议在 octop-gateway、记忆在 octop-memory、浏览器在 octop-browser——本仓库只做接线，别把库的行为复制进 `src/octop/`。
- **最小修改**：只动与任务直接相关的行；一个 PR 只解决一个问题；不顺手「美化」别人的代码。
- **可验证才算完成**：默认发布门槛是 `make all` 全绿；CI 在 Linux 和 Windows 双平台跑，测试别写死 POSIX 路径。

贡献流程（`CONTRIBUTING.md` 摘要）：

```text
fork / clone
→ make install + make install-hooks   # 钩子装一次：之后每次 commit 自动跑 make all + 前端 build
→ 从 develop 切 feature/* 分支        # PR 的 base 打向 develop，不是 main
→ 行为变更必须带测试                  # CI 跑 Linux 和 Windows
→ make all / make check-all 全绿
→ PR 里贴截图（UI 变更必须）；用户可见变更更新 CHANGELOG.md
```

### 延伸阅读

| 去处 | 看什么 |
|---|---|
| `AGENTS.md` | 模块边界、编码规范、目录规则的完整版 |
| `CONTRIBUTING.md` | 贡献流程与 PR 规范（中英双语） |
| `docs/architecture.md` 与 `docs/adr/` | 架构深读与关键设计决策（单进程模型、数据库后端） |
| `docs/api.md` 与 `/api/docs` | HTTP API 参考 |
| 四个外脑仓库 | octop-harness / octop-gateway / octop-memory / octop-browser——真正的发动机与外脑 |

上手的第一个练习：随便打开 `src/octop/infra` 里的一个文件，只看它的 import——数一数它依赖了哪几层，想想有没有越层。看懂 import，就看懂了这座城的 zoning。

## 16.4 本章小结

- 本地跑起来只有五步：装依赖 → 起服务 → 开控制台 → 配模型 → 建第一个专家；`make install` + `octop run` 即可起步。
- `src/octop` 就是四层大楼：`config / launch / api / cli / i18n / dashboard` 是骨架，`infra/` 是全部业务街区，依赖单向向内。
- 三条城规：依赖单向向内、行为属于库就改库、最小修改。
- 贡献四件事：从 develop 切分支、行为变更带测试、`make all` 全绿、PR 里贴截图。
- 真正的发动机与外脑在四个兄弟仓库里——教程给你地图，深海要自己去潜。

---

写到这一章，小 Octo 的十六站旅程到站了。第 1 章里，它先带你站上高处看了一座城：四层大楼、四颗外脑、十条街区；此后十五章，你们一起拆过发动机（第 2 章）、串起专家团（第 5 章）、铺过知识库（第 8 章）、装过长期记忆（第 9 章）、上了权限闸门（第 14 章），上一章还亲手组装了一台 Mini-Octop。现在，它把望远镜郑重地塞回你手里——航海图你已经会看了，桨也在你自己手上。愿你在 `src/octop` 的深海里，读出比自己教程更好的教程；也期待某一天，在贡献者名单里看到你的名字。

旅程到此结束，航行从此开始。谢谢你读到最后——小 Octo 在深海等你。

---

> **上一章**：[第 15 章 · 动手组装 Mini-Octop](ch15-mini-octop.md)
