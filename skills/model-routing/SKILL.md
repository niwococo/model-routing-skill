---
name: model-routing
description: 「先排模型组合、确认后再执行」规则包。安装或更新规则：写进 Claude Code 的 ~/.claude/CLAUDE.md 和 Codex 的 ~/.codex/AGENTS.md（换电脑、换账号、新装 Codex 时用）。规则还没装的环境里，也可以按它给当前任务排模型计划。
---

# model-routing

规则原文只有一处来源：Claude Code 版是 `references/rule-claude.md`，Codex 版是 `references/rule-codex.md`（路径都相对本 skill 目录）。本文件只讲怎么装、怎么用。

## 安装或更新

用户要安装、更新这套规则，或要把它带到新环境时：

1. 用绝对路径运行本 skill 目录下的 `python3 <skill 目录>/scripts/install.py`（脚本按自身位置找规则原文，和当前目录无关）。默认两边都装；只装一边加 `--claude` 或 `--codex`；拿不准时先加 `--dry-run` 看它会做什么。
   - 规则包在 `<!-- model-routing:start -->` 与 `<!-- model-routing:end -->` 之间写进目标文件：已有标记就只替换标记之间的内容，没有就追加到末尾，文件不存在就新建。标记外的内容一字不动。
   - 目标位置跟着 `CLAUDE_CONFIG_DIR` / `CODEX_HOME` 走，没设置时是 `~/.claude/CLAUDE.md` 和 `~/.codex/AGENTS.md`；配置目录不存在的一边跳过。
2. 退出码 2 表示文件里有标记之外手写的同名章节（`# 任务执行流程：先排模型组合，确认后再执行`）。把脚本打印的这一节原文给用户看，问是否换成新版；用户同意后加 `--replace-legacy` 重跑，不同意就停在这里。
3. 完成标准：脚本退出码 0、最后一行输出 `OK`（它会回读文件，核对标记各出现一次、标记之间与原文逐字一致）。把每个文件的结果（新增 / 替换 / 无变化 / 跳过）转述给用户，并说明规则从新开的会话起生效。

没有 python3 时，按第 1 步的写法手工编辑，完成后用 `grep -c 'model-routing:start'` 确认每个文件恰好 1 处。

## 按规则规划当前任务

规则还没装进全局配置、用户又要求这次按它来时：在 Claude Code 里读 `references/rule-claude.md`，在 Codex 里读 `references/rule-codex.md`，从第 1 步开始照做，列完计划表就停下等用户确认。全局配置（`~/.claude/CLAUDE.md` 或 `~/.codex/AGENTS.md`）里出现 `model-routing:start` 标记或这一节标题，就算已经装好：它已经在约束你，不必再读。
