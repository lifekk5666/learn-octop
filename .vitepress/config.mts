import { defineConfig } from 'vitepress'

const REPO = 'https://github.com/lifekk5666/learn-octop'
// 暂无自定义域名：先用 GitHub Pages 项目页地址；日后绑域名时把 base 改回 '/' 并更新 SITE
const SITE = 'https://lifekk5666.github.io/learn-octop'
const BASE = '/learn-octop/'

const chapters = [
  { text: '第 1 章 · 认识 Octop', link: '/chapters/ch01-what-is-octop' },
  { text: '第 2 章 · Agent Loop：智能体的大脑', link: '/chapters/ch02-agent-loop' },
  { text: '第 3 章 · 会话与多用户', link: '/chapters/ch03-sessions-and-threads' },
  { text: '第 4 章 · 专家 Experts', link: '/chapters/ch04-experts' },
  { text: '第 5 章 · 专家团 Teams', link: '/chapters/ch05-expert-teams' },
  { text: '第 6 章 · 子智能体与委派', link: '/chapters/ch06-subagents-and-delegation' },
  { text: '第 7 章 · 技能与插件', link: '/chapters/ch07-skills-and-plugins' },
  { text: '第 8 章 · 知识库：RAG', link: '/chapters/ch08-knowledge-base-rag' },
  { text: '第 9 章 · 记忆', link: '/chapters/ch09-memory' },
  { text: '第 10 章 · 通道：接入 IM', link: '/chapters/ch10-channels' },
  { text: '第 11 章 · 连接器 Connectors', link: '/chapters/ch11-connectors' },
  { text: '第 12 章 · 自动化：定时任务与主动关怀', link: '/chapters/ch12-automation-cron' },
  { text: '第 13 章 · ACP 协议', link: '/chapters/ch13-acp-protocol' },
  { text: '第 14 章 · 多用户与安全', link: '/chapters/ch14-multiuser-and-security' },
  { text: '第 15 章 · 动手组装 Mini-Octop', link: '/chapters/ch15-mini-octop' },
  { text: '第 16 章 · 进阶指引', link: '/chapters/ch16-advanced-guide' }
]

export default defineConfig({
  title: 'Learn Octop',
  description: 'Learn Octop：拆解开源多用户 AI Agent 平台 Octop 的 16 章解剖课——每章一个心智模型、一段可运行迷你代码、一次真实源码对照。',
  lang: 'zh-CN',
  base: BASE,
  cleanUrls: true,
  lastUpdated: false,
  // 仓库门面、社区文件与运营物料不是站点内容（README 里有 HTML <img> 与外部徽章）
  srcExclude: [
    'README.md',
    'README.en.md',
    'CONTRIBUTING.md',
    'CODE_OF_CONDUCT.md',
    'SECURITY.md',
    'THIRD-PARTY-NOTICES.md',
    'marketing/**',
    'chapters/README.md',
    '.github/**'
  ],
  head: [
    ['link', { rel: 'icon', type: 'image/svg+xml', href: `${BASE}assets/brand/avatar.svg` }],
    ['meta', { property: 'og:type', content: 'website' }],
    ['meta', { property: 'og:image', content: `${SITE}/assets/brand/social-preview.png` }],
    ['meta', { name: 'twitter:card', content: 'summary_large_image' }]
  ],
  themeConfig: {
    nav: [
      { text: '开始阅读', link: '/chapters/ch01-what-is-octop' },
      { text: 'English', link: '/en/' },
      { text: 'GitHub', link: REPO }
    ],
    sidebar: {
      '/chapters/': [
        {
          text: '第一部 · 地基',
          items: chapters.slice(0, 3)
        },
        {
          text: '第二部 · 专家体系',
          items: chapters.slice(3, 7)
        },
        {
          text: '第三部 · 数据与通道',
          items: chapters.slice(7, 12)
        },
        {
          text: '第四部 · 工程与进阶',
          items: chapters.slice(12, 16)
        }
      ]
    },
    search: { provider: 'local' },
    socialLinks: [{ icon: 'github', link: REPO }],
    footer: {
      message: '正文与配图 CC BY-NC-SA 4.0 · 代码 MIT · 基于自托管平台 Octop',
      copyright: 'Learn Octop'
    },
    outline: { level: [2, 3], label: '本页目录' },
    docFooter: { prev: '上一章', next: '下一章' },
    returnToTopLabel: '回到顶部',
    sidebarMenuLabel: '目录',
    darkModeSwitchLabel: '深色模式',
    langMenuLabel: '语言',
    notFound: {
      title: '页面不存在',
      quote: '这一页还在施工。回首页从第 1 章开始吧。',
      linkLabel: '回首页',
      linkText: '回首页'
    }
  }
})
