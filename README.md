# MnMei Skill

面向 MnMei AI 社群公开分享的 Agent Skills 仓库。

**来找沙龙上的文件整理方法？** [下载 MM 文件整理助手完整版 ZIP](https://github.com/JyIMn/MnMei-skill/releases/download/mm-workspace-steward-v1.2.0/mm-workspace-steward.zip) · [看新手说明](skills/mm-workspace-steward/README.md) · [复制日常规则](skills/mm-workspace-steward/assets/daily-rules.md)

解压后先看「先读我.txt」。可以只整理一次，也可以让 AI 根据现有目录[拟一份项目规则](skills/mm-workspace-steward/assets/project-rules.md)，以后创建文件时沿用。

当前公开 4 个 Skill，分别用于改写指令、深入分析、跨领域协作和整理文件。

安装和调用时请用小写目录名，如 `mm-workspace-steward`。

## 仓库结构

这个仓库是一个多 skill 集合，不是单 skill 仓库。每个 skill 都放在 `skills/<skill-id>/` 下面，后续新增 skill 也按这个结构扩展。

```text
skills/
  mm-enhance/
    SKILL.md
    references/
    agents/
  mm-deepen/
    SKILL.md
    agents/
  mm-range/
    SKILL.md
    agents/
  mm-workspace-steward/
    SKILL.md
    agents/
    assets/
    evals/
    references/
    scripts/
```

## 当前 Skill

| Skill | 用途 | 入口文件 |
|---|---|---|
| `MM-enhance` / `mm-enhance` | 优化 Prompt、补齐上下文、澄清目标、保留原意 | [`skills/mm-enhance/SKILL.md`](skills/mm-enhance/SKILL.md) |
| `MM-deepen` / `mm-deepen` | 做深不做大：先答专家四问（多做什么、原始素材、方法工具、外部裁判），再把任务重写成专家级版本 | [`skills/mm-deepen/SKILL.md`](skills/mm-deepen/SKILL.md) |
| `MM-range` / `mm-range` | 跨领域组队：交付物名词换动词，按动作组队（含红队），让角色做事而不是演戏，最后外部验收 | [`skills/mm-range/SKILL.md`](skills/mm-range/SKILL.md) |
| `MM-workspace-steward` / `mm-workspace-steward` | 本地和飞书文件归置、原料提炼、定稿与版本追溯、搬迁验收 | [新手说明](skills/mm-workspace-steward/README.md) · [Skill](skills/mm-workspace-steward/SKILL.md) |

## MM-enhance 适合什么场景

- 你要把一句模糊想法交给 AI 执行，但担心它理解偏。
- 你想把口语化需求改成可以复制到另一个 AI 对话里的 Prompt。
- 你知道自己想要一个结果，但还没说清楚输出格式、约束、判断标准。
- 你怀疑表层问题背后还有一个更重要的决策，需要 AI 顺手帮你点出来。

## MM-enhance 不适合什么场景

- 不适合替代事实核查、网页搜索或代码执行。
- 不适合在你只想要直接答案时强行扩写。
- 不适合把私人资料、账号、token、客户信息直接塞进公开 Prompt。

## 快速安装

### 方式一：让你的 AI Agent 安装

在支持 Agent Skills 的工具里，对你的 agent 说：

```text
帮我安装这个 skill：https://github.com/JyIMn/MnMei-skill/tree/main/skills/mm-enhance
安装后 skill 名称使用 mm-enhance，展示名是 MM-enhance。
```

### 方式二：手动安装到 Codex

```bash
tmpdir=$(mktemp -d)
git clone --depth 1 https://github.com/JyIMn/MnMei-skill.git "$tmpdir/MnMei-skill"
mkdir -p ~/.codex/skills/mm-enhance
cp -R "$tmpdir/MnMei-skill/skills/mm-enhance/." ~/.codex/skills/mm-enhance/
```

重启 Codex 或开启新任务后，使用：

```text
$mm-enhance <你的原始提示词>
```

### 方式三：手动安装到 Claude Code

```bash
tmpdir=$(mktemp -d)
git clone --depth 1 https://github.com/JyIMn/MnMei-skill.git "$tmpdir/MnMei-skill"
mkdir -p ~/.claude/skills/mm-enhance
cp -R "$tmpdir/MnMei-skill/skills/mm-enhance/." ~/.claude/skills/mm-enhance/
```

然后在 Claude Code 中使用：

```text
/mm-enhance <你的原始提示词>
```

安装其他 Skill 时，把上面命令里的 `mm-enhance` 换成对应的目录名即可。更多细节见 [`INSTALL.md`](INSTALL.md)。

## 使用示例

```text
$mm-enhance 我想让 AI 帮我研究一个同行账号为什么火，然后给我一套我自己能用的内容选题方向
```

它会先输出：

- 原始意图
- 必要时补出的深层需求
- 做了哪些改写
- 可复制的增强版 Prompt
- 是否继续执行的确认问题

其他 Skill 的用法

```text
/mm-deepen 帮我分析一下为什么这个月社群续费率掉了
/mm-range 我要给一家企业客户做一份 AI 培训报价方案
/mm-workspace-steward 请只读查看当前项目，建议新文件该放哪、哪些旧路径不能动。只在对话里给方案。
```

## 更新

如果已经安装过，可以重新覆盖安装当前子目录内容。

```bash
tmpdir=$(mktemp -d)
git clone --depth 1 https://github.com/JyIMn/MnMei-skill.git "$tmpdir/MnMei-skill"
mkdir -p ~/.codex/skills/mm-enhance
cp -R "$tmpdir/MnMei-skill/skills/mm-enhance/." ~/.codex/skills/mm-enhance/
```

Claude Code 用户把路径换成：

```bash
tmpdir=$(mktemp -d)
git clone --depth 1 https://github.com/JyIMn/MnMei-skill.git "$tmpdir/MnMei-skill"
mkdir -p ~/.claude/skills/mm-enhance
cp -R "$tmpdir/MnMei-skill/skills/mm-enhance/." ~/.claude/skills/mm-enhance/
```

## 许可

此仓库当前未附加开源许可证。公开访问不等于自动授予商业再分发、改名转售或二次发布权利；社群成员可以按本 README 安装和学习使用。
