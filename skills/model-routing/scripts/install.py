#!/usr/bin/env python3
"""把 model-routing 规则写进 Claude Code / Codex 的全局配置，并在缺少时铺好模型目录。

  python3 install.py                   两边都装（配置目录不存在的一边跳过）
  python3 install.py --claude          只装 Claude Code
  python3 install.py --codex           只装 Codex
  python3 install.py --dry-run         只显示会做什么，不写文件
  python3 install.py --replace-legacy  把标记外手写的同名章节换成新版
  python3 install.py --print claude    只把渲染好的规则打印出来（不写文件），claude 或 codex

规则模板是 references/rule.md，按工具填入 TOOLS 里的差异；模型目录模板是 references/catalog-<工具>.md，
只在本机还没有目录时拷过去，已有目录（含实测校准）一律不覆盖。

退出码：0 成功；1 出错；2 发现标记外手写的同名章节，需用户同意后加 --replace-legacy 重跑。
"""
import argparse
import os
import re
import shutil
import sys
from pathlib import Path

START = '<!-- model-routing:start -->'
END = '<!-- model-routing:end -->'
HEADING = '# 任务执行流程：先排模型组合，确认后再执行'
REFS = Path(__file__).resolve().parent.parent / 'references'
MARKED = re.compile(re.escape(START) + r'\n.*?' + re.escape(END) + r'\n?', re.S)

TOOLS = {
    'claude': {
        'name': 'Claude Code',
        'env': 'CLAUDE_CONFIG_DIR',
        'default_dir': '.claude',
        'config': 'CLAUDE.md',
        'values': {
            'DISPATCHERS': ' Agent / Workflow ',
            'TOP_PATHS': '子代理、Workflow、切换会话模型',
            'MODEL_SOURCE': '系统提示里列出的当前模型，以及 Agent 工具 `model` 参数可选的值；'
            '`haiku` / `sonnet` / `opus` / `fable` 这类简称总是指向该系列的最新版',
            'ANALYSIS_FALLBACK': '主会话不是强档模型时，派一个强档子代理做这一步。',
            'DISPATCH_HOW': '派子代理用 Agent 工具的 `model`、`effort` 参数。',
        },
    },
    'codex': {
        'name': 'Codex',
        'env': 'CODEX_HOME',
        'default_dir': '.codex',
        'config': 'AGENTS.md',
        'values': {
            'DISPATCHERS': '主会话',
            'TOP_PATHS': '子代理、切换会话模型',
            'MODEL_SOURCE': '`{base}/models_cache.json` 里可见的模型，Codex 会自己刷新这个文件',
            'ANALYSIS_FALLBACK': '当前会话不是强档配置时，派一个强档配置的子代理做这一步；派不了就先提醒我用 `/model` 切换。',
            'DISPATCH_HOW': '派子代理时指定模型和强度；Codex 不能给子任务单独指定模型时，计划里照样写清每个阶段的模型和强度，'
            '到需要切换的阶段先停下，提醒我用 `/model` 切换。',
        },
    },
}


def base_dir(key):
    tool = TOOLS[key]
    return Path(os.environ.get(tool['env']) or Path.home() / tool['default_dir'])


def show(path):
    """路径在家目录下时写成 ~/...，规则里更短也更通用。"""
    try:
        return '~/' + str(path.relative_to(Path.home()))
    except ValueError:
        return str(path)


def catalog_path(key):
    return base_dir(key) / 'model-routing' / 'catalog.md'


def render(key):
    base = show(base_dir(key))
    values = dict(TOOLS[key]['values'], CATALOG=show(catalog_path(key)))
    text = (REFS / 'rule.md').read_text(encoding='utf-8')
    for name, value in values.items():
        text = text.replace('{{' + name + '}}', value.replace('{base}', base))
    left = re.findall(r'\{\{\w+\}\}', text)
    if left:
        raise SystemExit(f'规则模板里还有没填的占位：{left}')
    return text.strip()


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
    return None if inner == rule else '标记之间的内容与渲染结果不一致'


def seed_catalog(key, dry_run):
    dst = catalog_path(key)
    if dst.exists():
        return f'{show(dst)} 已存在，不覆盖'
    if dry_run:
        return f'{show(dst)} 不存在，会从模板铺一份（dry-run，未写入）'
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REFS / f'catalog-{key}.md', dst)
    return f'{show(dst)} 已从模板铺好'


def main():
    parser = argparse.ArgumentParser(description='安装或更新 model-routing 规则')
    parser.add_argument('--claude', action='store_true', help='只装 Claude Code')
    parser.add_argument('--codex', action='store_true', help='只装 Codex')
    parser.add_argument('--dry-run', action='store_true', help='只显示会做什么，不写文件')
    parser.add_argument('--replace-legacy', action='store_true', help='把标记外手写的同名章节换成新版')
    parser.add_argument('--print', dest='print_tool', choices=sorted(TOOLS), help='只打印渲染好的规则')
    args = parser.parse_args()

    if args.print_tool:
        print(render(args.print_tool))
        return 0

    both = not (args.claude or args.codex)
    errors = legacy = False
    for key, explicit in (('claude', args.claude), ('codex', args.codex)):
        if not (explicit or both):
            continue
        name, base = TOOLS[key]['name'], base_dir(key)
        path = base / TOOLS[key]['config']
        if not base.is_dir():
            print(f'{name}: 跳过，配置目录不存在（{base}）')
            errors = errors or explicit
            continue
        rule = render(key)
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
        else:
            if action != '无变化':
                path.write_text(new, encoding='utf-8')
            err = verify(path, rule)
            if err:
                print(f'{name}: 出错，{path} 核对失败：{err}')
                errors = True
                continue
            print(f'{name}: {path} → {action}')
        print(f'{name}: 模型目录 {seed_catalog(key, args.dry_run)}')

    if errors:
        return 1
    if legacy:
        print('发现手写的旧版章节：用户同意替换后，加 --replace-legacy 重跑。')
        return 2
    print('dry-run 结束，未写入任何文件。' if args.dry_run else 'OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
