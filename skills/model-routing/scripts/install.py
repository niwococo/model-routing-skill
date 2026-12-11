#!/usr/bin/env python3
"""把 model-routing 规则写进 Claude Code / Codex 的全局配置。

  python3 install.py                   两边都装（配置目录不存在的一边跳过）
  python3 install.py --claude          只装 Claude Code
  python3 install.py --codex           只装 Codex
  python3 install.py --dry-run         只显示会做什么，不写文件
  python3 install.py --replace-legacy  把标记外手写的同名章节换成新版

退出码：0 成功；1 出错；2 发现标记外手写的同名章节，需用户同意后加 --replace-legacy 重跑。
"""
import argparse
import os
import re
import sys
from pathlib import Path

START = '<!-- model-routing:start -->'
END = '<!-- model-routing:end -->'
HEADING = '# 任务执行流程：先排模型组合，确认后再执行'
REFS = Path(__file__).resolve().parent.parent / 'references'
MARKED = re.compile(re.escape(START) + r'\n.*?' + re.escape(END) + r'\n?', re.S)


def build_targets(args):
    both = not (args.claude or args.codex)
    targets = []
    if args.claude or both:
        base = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude')
        targets.append(('Claude Code', base, base / 'CLAUDE.md', REFS / 'rule-claude.md', args.claude))
    if args.codex or both:
        base = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex')
        targets.append(('Codex', base, base / 'AGENTS.md', REFS / 'rule-codex.md', args.codex))
    return targets


def legacy_span(text):
    """标记外手写的同名章节：从标题行到下一个一级标题（或文件末尾）。"""
    m = re.search('^' + re.escape(HEADING) + r'[ \t]*$', text, re.M)
    if not m:
        return None
    nxt = re.search(r'^# ', text[m.end():], re.M)
    return m.start(), (m.end() + nxt.start()) if nxt else len(text)


def compute(text, block, replace_legacy):
    """返回 (新内容, 动作)。动作：新增 / 替换 / 替换旧版 / 无变化 / legacy（此时新内容是旧章节原文）。"""
    found = MARKED.findall(text)
    if len(found) > 1:
        raise ValueError('标记出现了不止一对，请先手工清理')
    if found:
        new = MARKED.sub(lambda _: block, text, count=1)
        return new, ('无变化' if new == text else '替换')
    if START in text or END in text:
        raise ValueError('只找到半个标记，请先手工清理')
    span = legacy_span(text)
    if span:
        if not replace_legacy:
            return text[span[0]:span[1]], 'legacy'
        rest = text[span[1]:]
        return text[:span[0]] + block + ('\n' + rest if rest.strip() else ''), '替换旧版'
    prefix = text.rstrip('\n') + '\n\n' if text.strip() else ''
    return prefix + block, '新增'


def verify(path, rule):
    text = path.read_text(encoding='utf-8')
    if text.count(START) != 1 or text.count(END) != 1:
        return '标记数量不对'
    inner = text.split(START, 1)[1].split(END, 1)[0].strip()
    return None if inner == rule else '标记之间的内容与原文不一致'


def main():
    parser = argparse.ArgumentParser(description='安装或更新 model-routing 规则')
    parser.add_argument('--claude', action='store_true', help='只装 Claude Code')
    parser.add_argument('--codex', action='store_true', help='只装 Codex')
    parser.add_argument('--dry-run', action='store_true', help='只显示会做什么，不写文件')
    parser.add_argument('--replace-legacy', action='store_true', help='把标记外手写的同名章节换成新版')
    args = parser.parse_args()

    errors = legacy = False
    for name, base, path, ref, explicit in build_targets(args):
        if not base.is_dir():
            print(f'{name}: 跳过，配置目录不存在（{base}）')
            errors = errors or explicit
            continue
        rule = ref.read_text(encoding='utf-8').strip()
        block = f'{START}\n{rule}\n{END}\n'
        text = path.read_text(encoding='utf-8') if path.exists() else ''
        try:
            new, action = compute(text, block, args.replace_legacy)
        except ValueError as e:
            print(f'{name}: 出错，{path}：{e}')
            errors = True
            continue
        if action == 'legacy':
            print(f'{name}: {path} 里有标记外手写的同名章节，原文如下：\n\n{new.rstrip()}\n')
            legacy = True
            continue
        if args.dry_run:
            print(f'{name}: {path} → {action}（dry-run，未写入）')
            continue
        if action != '无变化':
            path.write_text(new, encoding='utf-8')
        err = verify(path, rule)
        if err:
            print(f'{name}: 出错，{path} 核对失败：{err}')
            errors = True
            continue
        print(f'{name}: {path} → {action}')

    if errors:
        return 1
    if legacy:
        print('发现手写的旧版章节：用户同意替换后，加 --replace-legacy 重跑。')
        return 2
    print('dry-run 结束，未写入任何文件。' if args.dry_run else 'OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
