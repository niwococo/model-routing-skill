#!/usr/bin/env python3
"""把 Codex 的模型缓存（$CODEX_HOME/models_cache.json，默认 ~/.codex）转成 markdown 表，刷新模型目录时用。

只列 visibility 为 list 的模型（Codex 模型选择器里能看到的），按 Codex 给的 priority 排序。
缓存里没有价格，价格要另查 OpenAI 官方价格页。
"""
import json
import os
import sys
from pathlib import Path


def cell(value):
    return str(value).replace('|', '/').replace('\n', ' ')


def main():
    base = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex')
    path = base / 'models_cache.json'
    if not path.exists():
        print(f'找不到 {path}：Codex 没装，或还没启动过。', file=sys.stderr)
        return 1
    data = json.loads(path.read_text(encoding='utf-8'))
    models = sorted(
        (m for m in data.get('models', []) if m.get('visibility') == 'list'),
        key=lambda m: m.get('priority', 999),
    )
    print(f'缓存时间：{data.get("fetched_at")}　Codex 版本：{data.get("client_version")}　可见模型：{len(models)} 个\n')
    print('| 模型 | 说明 | 可选强度（默认） | 上下文 | 加速档 | 升级到 |')
    print('|---|---|---|---|---|---|')
    for m in models:
        levels = [x.get('effort') if isinstance(x, dict) else x for x in m.get('supported_reasoning_levels') or []]
        upgrade = m.get('upgrade')
        if isinstance(upgrade, dict):
            upgrade = upgrade.get('model') or upgrade.get('slug') or json.dumps(upgrade, ensure_ascii=False)
        row = [
            m.get('slug'),
            m.get('description', ''),
            f'{" / ".join(levels)}（{m.get("default_reasoning_level")}）',
            m.get('context_window', ''),
            ' / '.join(m.get('additional_speed_tiers') or []) or '—',
            upgrade or '—',
        ]
        print('| ' + ' | '.join(cell(v) for v in row) + ' |')
    return 0


if __name__ == '__main__':
    sys.exit(main())
