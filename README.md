# research-first

做网页前端之前先调研拿到实数，绝不靠印象，顺手把 AI 味去干净，文案和设计两半都去。一个符合 [Agent Skills](https://agentskills.io/specification) 规范的 skill，从落地页到后台，从文档站到邮件都能用。

Research first, never from memory. An [Agent Skills](https://agentskills.io)-compatible skill for any web front-end task: read the real thing and measure it before designing or coding, then remove the AI flavor from both the copy and the design. The instructions are in Chinese.

## 为什么需要它

模型的默认输出会收敛到同一批安全的选择，卡片，圆角和形容词都差不多。靠印象写出来的方案和代码还会在细节上出错，比如把没读过的产品描述成另一个样子，或者引用一个不存在的变量。

这个 skill 改的是做事的顺序，先取证再动手，并且自带一套量得出来的工具。AI 味从哪来，分层的整理在 [`sources-of-ai-flavor.md`](skills/research-first/references/sources-of-ai-flavor.md)。

## 七步流程

1. 分清这次要的是什么
2. 读真东西，拿实数。读项目现状，读三到五个参照作品的原始 HTML 和样式表，读规范和数据
3. 定立场，出方案。一屏只押一件事，写清放弃了什么，落成令牌表和样张
4. 该用户拍板的，一次问清
5. 在暂存里施工
6. 轻检查，够用就停
7. 交付，收尾

动手之前先过三条底线：

- 没有实数不开方案
- 没有样张不铺开
- 没在真环境跑过的新交互不上线

## 用户不在线的时候

一句话直接要一个页面，提问和调研都做不了。SKILL.md 里另有一节“一键生成时”走这种情况，用一套默认立场和一份交付前自查，替没人做的调研和验收兜底。口味未知时用默认立场，用户给过参照或者满意的作品，以那个为准。

- 一屏只有一个主体，主体要有体量，并且和其余部分拉开层级
- 颜色从题目里的东西上定，强调色只有一个
- 题目没给的事实不编，也不放评价和用户数
- 按压，键盘焦点和减少动效三样齐全，文案里没有语料符号

## 安装

脚本需要 Python 3.6 及以上（只用标准库）和 Node（查脚本语法，跑 DOM 桩）。

用 [skills](https://github.com/vercel-labs/skills) 命令行（Node.js 22.20 以上）：

```bash
npx skills add wang11453/research-first
```

它把 skill 装进 `.agents/skills/research-first`，并处理各个工具自己的目录，Claude Code，Codex，Cursor 和 OpenCode 等都支持。加 `-g` 装到用户目录。

或者手动：

```bash
git clone https://github.com/wang11453/research-first.git
mkdir -p .agents/skills
cp -r research-first/skills/research-first .agents/skills/
```

`.agents/skills/` 是跨工具的通用位置。工具不认这个位置时，把同一个目录拷到它认的地方，比如 ZCode 的 `.zcode/skills/`，其他工具的位置查各自的文档。

## 用法

装好之后正常提需求就行。任务碰到网页，或者用户说“去调研”“不要凭印象”“去AI味”“要高级感”时会自动加载。也可以直接跑脚本：

```bash
python3 -I .agents/skills/research-first/scripts/measure_page.py 渲染后的页面.html
python3 -I .agents/skills/research-first/scripts/check_page.py 渲染后的页面.html
```

量尺输出页面的刻度和 AI 味指标。样式一侧有字号，字重，间距，色值，圆角，阴影和动效的种数与条数。文案一侧有眉题，序号，营销套话，语料符号和可见文字里的表情。工具类写法的页面另有渐变，毛玻璃和紫系调色板的读数。传 `.md` 或 `.txt` 可以量 README 和文档这样的纯文案。门禁查标签闭合和样式表语法，没定义的变量，减少动效里的布局声明，还有 JSON-LD 和内联脚本语法。两个脚本都有 `--help`。带交互的页面再用 DOM 桩把脚本加载起来，`clickall.js` 会把每个按钮点一遍，报出抛错的。

## 目录

```
research-first/
├── README.md
├── LICENSE
└── skills/
    └── research-first/
        ├── SKILL.md
        ├── references/   调研怎么做，各类页面的重灾区，文案，设计，来源，检查，项目约定模板
        ├── scripts/      量尺，门禁，DOM 树，DOM 桩，点一遍按钮
        └── fixtures/     三个已知答案的夹具
```

## 脚本有没有坏

到一台新机器上先跑三个夹具，期望的读数写在 [`references/checks.md`](skills/research-first/references/checks.md) 的末尾：

```bash
cd .agents/skills/research-first
python3 -I scripts/check_page.py fixtures/known.html fixtures/broken.html fixtures/utility.html
python3 -I scripts/measure_page.py fixtures/known.html fixtures/utility.html
```

## 改这个 skill

- 守住 [Agent Skills 规范](https://agentskills.io/specification)：`name` 与目录同名，`description` 不超过 1024 字，正文 500 行以内，引用只深一层。官方的校验工具是 `skills-ref validate skills/research-first`
- 写进去的数和引文，动笔前核过原文，核不到的不写。自己的实测和别人的统计要分清
- 写完用自己的尺子量一遍文案。行内加粗当小标题，冒号解释句连用，并列项全用逗号串，“不是 A，是 B”的框架，都是这份 skill 自己踩过的
- 里面不放任何项目私有的东西，路径，人名和个人口味都算。项目约定另写成一份私有的 skill 或 AGENTS.md，模板在 `references/project-conventions.md`

## 许可

[![License: MITNC-1.1](https://img.shields.io/badge/License-MITNC--1.1-red.svg)](https://github.com/the-shop/mitnc/blob/v1.1/LICENSE)

MITNC-1.1，和 MIT 一样自由：谁都能用，能改，能商用

只有一种人除外：拿公开作品训练大模型，又对外封锁研究能力，或把前沿能力只留给少数人的实验室，以及它的爬虫和服务

这是 source-available 许可，不是 OSI 定义的开源许可，全文见 [LICENSE](LICENSE)
