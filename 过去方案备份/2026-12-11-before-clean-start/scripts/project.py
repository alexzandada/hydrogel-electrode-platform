#!/usr/bin/env python3
"""Cross-platform, standard-library project handoff helper. No commits or pushes."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
CST = dt.timezone(dt.timedelta(hours=8))


def git(*args, check=True):
    p = subprocess.run(['git', '-C', str(ROOT), *args], text=True,
                       encoding='utf-8', errors='replace', stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE)
    if check and p.returncode:
        raise RuntimeError(p.stderr.strip() or 'Git operation failed')
    return p


def out(*args):
    return git(*args).stdout.strip()


def repo():
    if Path(out('rev-parse', '--show-toplevel')).resolve() != ROOT:
        raise RuntimeError('Open this project as its own Git repository first.')
    out('rev-parse', '--verify', 'HEAD')


def clean():
    if out('status', '--porcelain'):
        raise RuntimeError('Unsaved Git changes: review and commit first; nothing was discarded.')
    for marker in ['MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge', 'rebase-apply']:
        path = Path(out('rev-parse', '--git-path', marker))
        if not path.is_absolute():
            path = ROOT / path
        if path.exists():
            raise RuntimeError('A Git operation is in progress; finish it before switching tasks.')


def fetch():
    out('remote', 'get-url', 'origin')
    git('fetch', 'origin')


def valid_task(value):
    if not re.fullmatch(r'T[0-9]{3,}', value):
        raise argparse.ArgumentTypeError('Task must look like T005.')
    return value


def valid_slug(value):
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', value):
        raise argparse.ArgumentTypeError('Use lowercase English, numbers, and hyphens.')
    return value


def valid_branch(value):
    if not re.fullmatch(r'task/T[0-9]{3,}-(?:mac|win)-[a-z0-9]+(?:-[a-z0-9]+)*', value):
        raise argparse.ArgumentTypeError('Expected task/T005-mac-baseline-review style branch.')
    return value


def snapshot():
    repo()
    upstream = git('rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{upstream}', check=False)
    tracking = upstream.stdout.strip() if upstream.returncode == 0 else '(no upstream)'
    divergence = '(unknown; run fetch before relying on remote state)'
    if upstream.returncode == 0:
        divergence = out('rev-list', '--left-right', '--count', 'HEAD...@{upstream}')
    return {'time': dt.datetime.now(CST).isoformat(timespec='seconds'),
            'branch': out('branch', '--show-current') or '(detached HEAD)',
            'base_commit': out('rev-parse', 'HEAD'), 'upstream': tracking,
            'ahead_behind_cached': divergence,
            'changes': out('status', '--short') or '(clean)'}


def unique_file(folder, stem, suffix='.md'):
    folder.mkdir(parents=True, exist_ok=True)
    return folder / (stem + '-' + uuid.uuid4().hex[:8] + suffix)


def render_snapshot(s):
    return '\n'.join('- {}: {}'.format(k, v) for k, v in s.items())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    sub.add_parser('status', help='Read local state; does not fetch.')
    sub.add_parser('verify', help='Verify original V3 files against baseline hashes.')
    start = sub.add_parser('start', help='Fetch, then create a new task branch from origin/main.')
    start.add_argument('--task', required=True, type=valid_task)
    start.add_argument('--device', required=True, choices=['mac', 'win'])
    start.add_argument('--slug', required=True, type=valid_slug)
    resume = sub.add_parser('resume', help='Fetch, then switch to and fast-forward a task branch.')
    resume.add_argument('--branch', required=True, type=valid_branch)
    handoff = sub.add_parser('handoff', help='Write a new record; never commits or pushes.')
    handoff.add_argument('--task', required=True, type=valid_task)
    handoff.add_argument('--device', required=True, choices=['mac', 'win'])
    handoff.add_argument('--summary', required=True)
    handoff.add_argument('--next-step', required=True)
    sub.add_parser('context', help='Create a Markdown context snapshot for ChatGPT upload.')
    args = p.parse_args()
    if args.action == 'verify':
        manifest = json.loads((ROOT / 'docs/BASELINE_SHA256.json').read_text(encoding='utf-8'))
        errors = []
        for name, expected in manifest['files'].items():
            f = ROOT / name
            if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != expected:
                errors.append(name)
        if errors:
            raise RuntimeError('Baseline differs (may be intentional; review changes):\n' + '\n'.join(errors))
        print('PASS: {} original V3 files unchanged.'.format(len(manifest['files'])))
        return
    repo()
    if args.action == 'status':
        print(render_snapshot(snapshot()))
        print('Remote tracking is cached; no fetch was performed.')
    elif args.action == 'start':
        clean()
        fetch()
        branch = 'task/{}-{}-{}'.format(args.task, args.device, args.slug)
        if git('show-ref', '--verify', '--quiet', 'refs/heads/' + branch, check=False).returncode == 0:
            raise RuntimeError('Branch already exists; use resume, or a new task/slug.')
        if git('show-ref', '--verify', '--quiet', 'refs/remotes/origin/' + branch, check=False).returncode == 0:
            raise RuntimeError('Remote task branch already exists; use resume.')
        out('rev-parse', '--verify', 'refs/remotes/origin/main')
        git('switch', '--no-track', '-c', branch, 'refs/remotes/origin/main')
        print('Started ' + branch + '; no files committed or pushed.')
    elif args.action == 'resume':
        clean()
        fetch()
        b = args.branch
        remote_ref = 'refs/remotes/origin/' + b
        out('rev-parse', '--verify', remote_ref)
        local_ref = 'refs/heads/' + b
        if git('show-ref', '--verify', '--quiet', local_ref, check=False).returncode == 0:
            ahead = int(out('rev-list', '--count', remote_ref + '..' + local_ref))
            if ahead:
                raise RuntimeError('Local task has commits absent from origin; preserve and review before resuming.')
            git('switch', b)
            git('merge', '--ff-only', remote_ref)
            git('branch', '--set-upstream-to=origin/' + b, b)
        else:
            git('switch', '--track', '-c', b, 'origin/' + b)
        print('Resumed ' + b + ' at ' + out('rev-parse', 'HEAD'))
    elif args.action == 'handoff':
        s = snapshot()
        if not s['branch'].startswith('task/' + args.task + '-'):
            raise RuntimeError('Current branch does not match the handoff task; no record written.')
        stamp = dt.datetime.now(CST).strftime('%Y%m%d-%H%M%S')
        f = unique_file(ROOT / 'docs/handoffs', '{}-{}-{}'.format(stamp, args.task, args.device))
        body = ('# 任务交接 {}\n\n{}\n\n## 已完成及验证证据\n\n{}\n\n'
                '## 接手第一步\n\n{}\n\n## 交接状态\n\n'
                '此记录尚未提交/推送。base_commit为生成前HEAD；提交后以实际推送SHA为准。\n'
                '请补充尚未保存的应用、未完成项、待确认项及二进制编辑设备。\n').format(
                    args.task, render_snapshot(s), args.summary, args.next_step)
        with f.open('x', encoding='utf-8', newline='\n') as handle:
            handle.write(body)
        print(f.relative_to(ROOT))
    elif args.action == 'context':
        s = snapshot()
        stamp = dt.datetime.now(CST).strftime('%Y%m%d-%H%M%S')
        parts = ['# 水凝胶平台上下文快照\n\n' + render_snapshot(s),
                 '这是生成时快照；未提交更改可能已包含。base_commit不代表全部快照内容已推送。']
        names = ['README.md', 'AGENTS.md', 'PROJECT_STATE.md', 'TASKS.md', 'DECISIONS.md',
                 'docs/CHATGPT_PROJECT_INSTRUCTIONS.md']
        handoffs = sorted((ROOT / 'docs/handoffs').glob('*.md'))
        names += [str(f.relative_to(ROOT)) for f in handoffs if f.name != 'TEMPLATE.md'][-3:]
        for name in names:
            parts.append('\n---\n\n# 文件：' + name + '\n\n' + (ROOT / name).read_text(encoding='utf-8'))
        f = unique_file(ROOT / 'outputs/handoffs', 'CHATGPT_CONTEXT-' + stamp)
        with f.open('x', encoding='utf-8', newline='\n') as handle:
            handle.write('\n\n'.join(parts) + '\n')
        print(f.relative_to(ROOT))


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, OSError, ValueError) as error:
        print('STOP: ' + str(error), file=sys.stderr)
        sys.exit(1)
