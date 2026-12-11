# model-routing

给 Claude Code / Codex 用的一条全局规则：每个任务先用强模型分析复杂度、token 和时间，按子任务难度排出分档的模型组合，列成计划表，等你确认后再执行。最强一档（Claude 的 Fable、Codex 的 gpt-6.2-astra）每次使用前都要先问你。省 token 和高质量同等重要。

纯问答直接回答；改动集中在一两个文件的小任务可以只用一个模型，但照样列计划、等确认。

规则原文：

- Claude Code 版：[`skills/model-routing/references/rule-claude.md`](skills/model-routing/references/rule-claude.md)
- Codex 版：[`skills/model-routing/references/rule-codex.md`](skills/model-routing/references/rule-codex.md)

## 安装

规则写进全局配置后，从新开的会话起生效。重复安装就是更新，不会写出第二份。

### 方式一：直接跑脚本（最快）

```bash
git clone https://github.com/niwococo/model-routing-skill.git
python3 model-routing-skill/skills/model-routing/scripts/install.py
```

默认两边都装（配置目录不存在的一边跳过）；只装一边加 `--claude` 或 `--codex`，先看效果加 `--dry-run`。

### 方式二：Claude Code 插件

```
/plugin marketplace add niwococo/model-routing-skill
/plugin install model-routing@model-routing-skill
```

然后对 Claude 说「安装 model-routing 规则」。

### 方式三：Codex skill

把 `skills/model-routing` 复制到 `~/.codex/skills/`，然后对 Codex 说「安装 model-routing 规则」。

## 改规则、换模型

模型会更新换代。改 `references/` 里对应的规则文件，再跑一次安装脚本：规则写在 `<!-- model-routing:start -->` 和 `<!-- model-routing:end -->` 之间，脚本只整体替换这一段，标记外的内容不动。
