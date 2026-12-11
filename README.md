# model-routing

给 Claude Code / Codex 用的一条全局规则：每个任务先用强档模型分析复杂度、token、成本和时间，按子任务难度排出分档的模型组合，列成计划表，等你确认后再执行。省 token 和高质量同等重要，省多少按价格算。

- **规则只认档位**：快档、标准档、强档、顶档。顶档是在用模型里单价最高的那一档，每次使用前都要先问你；目录里没登记过的新模型，一律先按顶档对待。
- **型号、单价、速度放进模型目录**：每台机器一份，在 `~/.claude/model-routing/catalog.md` 和 `~/.codex/model-routing/catalog.md`。模型换代或调价时只刷新目录，不用改规则。
- **自动发现该刷新了**：每次规划都拿当前能用的模型（Claude Code 看系统提示和 Agent 工具的可选模型，Codex 读 `~/.codex/models_cache.json`）对照目录；对不上或目录超过 30 天，就在计划里加一个「刷新模型目录」阶段。
- **越用越准**：执行后实际 token 或耗时和估算差一倍以上，就记进目录的「实测校准」，下次估算用。
- 纯问答直接回答；改动集中在一两个文件、主会话自己做更省的小任务可以只用一个模型，但照样列计划、等确认。

规则模板：[`skills/model-routing/references/rule.md`](skills/model-routing/references/rule.md)；目录初始快照：[`catalog-claude.md`](skills/model-routing/references/catalog-claude.md)、[`catalog-codex.md`](skills/model-routing/references/catalog-codex.md)（2026-12-11）。

## 安装

规则写进全局配置后，从新开的会话起生效。重复安装就是更新，不会写出第二份；本机已有的模型目录不会被覆盖。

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

然后对 Claude 说「安装 model-routing 规则」。之后想刷新目录，说「刷新模型目录」。

### 方式三：Codex skill

把 `skills/model-routing` 复制到 `~/.codex/skills/`，然后对 Codex 说「安装 model-routing 规则」。

## 改规则

改 `references/rule.md`，再跑一次安装脚本：规则写在 `<!-- model-routing:start -->` 和 `<!-- model-routing:end -->` 之间，脚本只整体替换这一段，标记外的内容不动。两个工具的差异（派子代理的方式、模型列表从哪读）在 `scripts/install.py` 的 `TOOLS` 里。
