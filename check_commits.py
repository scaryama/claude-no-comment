import argparse
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from no_comment_hook import new_comments


def git(repo, *args):
    return subprocess.run(['git', '-c', 'core.quotepath=false', '-C', repo, *args], capture_output=True)


def show(repo, rev, path):
    return git(repo, 'show', f'{rev}:{path}').stdout.decode('utf-8-sig', 'replace').replace('\r\n', '\n')


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(description='내 최근 .cs 커밋에 새 주석이 들어갔는지 센다 (현재 폴더의 git 저장소)')
    ap.add_argument('count', nargs='?', type=int, default=20, help='볼 커밋 수 (기본 20)')
    ap.add_argument('--since', help='이 날짜 이후 커밋만 (예: 2026-12-02)')
    args = ap.parse_args()
    top = git(os.getcwd(), 'rev-parse', '--show-toplevel')
    if top.returncode:
        print('git 저장소 폴더에서 실행하세요.')
        sys.exit(1)
    repo = top.stdout.decode('utf-8').strip()
    author = git(repo, 'config', 'user.name').stdout.decode('utf-8').strip()
    log_args = ['log', f'--author={author}', '--no-merges', '-n', str(args.count), '--date=short', '--format=%h|%ad|%s']
    if args.since:
        since = args.since + ' 00:00' if re.fullmatch(r'\d{4}-\d{2}-\d{2}', args.since) else args.since
        log_args.append(f'--since={since}')
    log = git(repo, *log_args, '--', '*.cs')
    total = bad = 0
    for line in log.stdout.decode('utf-8').splitlines():
        sha, date, subject = line.split('|', 2)
        files = git(repo, 'diff-tree', '--no-commit-id', '--name-only', '-r', '--diff-filter=AM', sha)
        found = []
        for f in files.stdout.decode('utf-8').splitlines():
            if not f.endswith('.cs'):
                continue
            before = show(repo, sha + '^', f) if git(repo, 'cat-file', '-e', f'{sha}^:{f}').returncode == 0 else ''
            found += [(os.path.basename(f), c) for c in new_comments(os.path.join(repo, f), before, show(repo, sha, f), sha + '^')]
        total += 1
        bad += bool(found)
        print(f'{sha} {date}  새 주석 {len(found):3d}  {subject[:50]}')
        for name, c in found[:3]:
            print(f'        {name}: {c[:80]}')
    print(f'\n커밋 {total}개 중 새 주석이 든 커밋 {bad}개 (작성자 {author}, {repo})')


if __name__ == '__main__':
    main()
