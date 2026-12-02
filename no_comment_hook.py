import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter

ALLOWED = re.compile(r'^//==== (Public|Event|Private|Protected|Protected Override) ====$|^// TDS: ')
NO_TEXT = re.compile(r'<[^>]*>|[/*\s]')


def skip_string(text, pos, verbatim):
    n = len(text)
    pos += 1
    while pos < n:
        ch = text[pos]
        if verbatim:
            if ch == '"':
                if pos + 1 < n and text[pos + 1] == '"':
                    pos += 2
                    continue
                return pos + 1
        else:
            if ch == '\\':
                pos += 2
                continue
            if ch == '"':
                return pos + 1
            if ch == '\n':
                return pos
        pos += 1
    return n


def scan_comments(text):
    found = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        nxt = text[i + 1] if i + 1 < n else ''
        if c == '/' and nxt == '/':
            end = text.find('\n', i)
            end = n if end < 0 else end
            body = text[i:end].strip()
            found.append((body, body))
            i = end
        elif c == '/' and nxt == '*':
            end = text.find('*/', i + 2)
            end = n if end < 0 else end + 2
            body = text[i:end]
            found.append((' '.join(body.split()), body.split('\n')[0].strip()))
            i = end
        elif c == '"':
            i = skip_string(text, i, False)
        elif c in '@$':
            j = i
            while j < n and j - i < 2 and text[j] in '@$':
                j += 1
            if j < n and text[j] == '"':
                i = skip_string(text, j, '@' in text[i:j])
            else:
                i = j
        elif c == "'":
            j = i + 3 if nxt == '\\' else i + 2
            k = text.find("'", j)
            i = k + 1 if 0 <= k - i <= 10 else i + 1
        else:
            i += 1
    return [f for f in found if not ALLOWED.match(f[0])]


def read_file(path):
    try:
        with open(path, 'rb') as f:
            return f.read().decode('utf-8-sig', errors='replace').replace('\r\n', '\n')
    except OSError:
        return ''


def before_after(tool, ti):
    path = ti.get('file_path', '')
    if tool == 'Write':
        return read_file(path), ti.get('content', '').replace('\r\n', '\n')
    edits = ti.get('edits') or [ti]
    before = read_file(path)
    after = before
    for e in edits:
        old = e.get('old_string', '').replace('\r\n', '\n')
        new = e.get('new_string', '').replace('\r\n', '\n')
        if not old or old not in after:
            return ('\n'.join(e.get('old_string', '') for e in edits),
                    '\n'.join(e.get('new_string', '') for e in edits))
        after = after.replace(old, new) if e.get('replace_all') else after.replace(old, new, 1)
    return before, after


def added_comments(before, after):
    old = Counter(key for key, _ in scan_comments(before))
    added = []
    for key, probe in scan_comments(after):
        if old[key] > 0:
            old[key] -= 1
        else:
            added.append((key, probe))
    return added


def in_repo(path, probes, rev='HEAD'):
    d = os.path.dirname(os.path.abspath(path))
    while not os.path.isdir(d):
        if os.path.dirname(d) == d:
            return set()
        d = os.path.dirname(d)
    with tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False) as f:
        f.write('\n'.join(probes).encode('utf-8'))
    try:
        out = subprocess.run(['git', '-C', d, 'grep', '-F', '-h', '-I', '-f', f.name, rev, '--', ':(top)*.cs'],
                             capture_output=True).stdout
    finally:
        os.unlink(f.name)
    lines = out.decode('utf-8', errors='replace').splitlines()
    return {p for p in probes if any(p in line for line in lines)}


def new_comments(path, before, after, rev='HEAD'):
    added = [a for a in added_comments(before, after) if NO_TEXT.sub('', a[1])]
    if not added:
        return []
    known = in_repo(path, sorted({p for _, p in added}), rev)
    return [key for key, probe in added if probe not in known]


def main():
    data = json.loads(sys.stdin.buffer.read().decode('utf-8'))
    ti = data.get('tool_input') or {}
    path = ti.get('file_path', '')
    if not path.lower().endswith('.cs'):
        return
    added = new_comments(path, *before_after(data.get('tool_name', ''), ti))
    if not added:
        return
    lines = '\n'.join('  ' + t[:100] for t in added[:10])
    reason = (f'주석 금지: 새로 넣은 주석 {len(added)}개를 빼고 다시 쓰세요. '
              f'기존 주석은 그대로 둬도 됩니다. 설명은 주석 대신 답변에 씁니다.\n{lines}')
    print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse',
                                             'permissionDecision': 'deny',
                                             'permissionDecisionReason': reason}}))


if __name__ == '__main__':
    main()
