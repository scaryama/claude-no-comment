import json
import os
import shutil
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'no_comment_hook.py')
KNOWN = '// 저장소에 이미 있는 설명 주석 qq17'


def hook(tool, ti):
    p = subprocess.run([sys.executable, HOOK], capture_output=True,
                       input=json.dumps({'tool_name': tool, 'tool_input': ti}).encode('utf-8'))
    if p.returncode:
        return 'error: ' + p.stderr.decode('utf-8', 'replace')
    return 'deny' if p.stdout.strip() else 'allow'


def make_repo(path):
    os.makedirs(path)
    with open(os.path.join(path, 'Known.cs'), 'wb') as f:
        f.write(f'class Known\n{{\n    {KNOWN}\n    int k;\n}}\n'.encode('utf-8'))
    git = ['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', '-c', 'core.autocrlf=false', '-C', path]
    subprocess.run(['git', '-c', 'init.defaultBranch=main', 'init', '-q', path], check=True)
    subprocess.run(git + ['add', 'Known.cs'], check=True)
    subprocess.run(git + ['commit', '-q', '-m', 'known'], check=True)


def main():
    tmp = tempfile.mkdtemp()
    existing = os.path.join(tmp, 'Existing.cs')
    with open(existing, 'wb') as f:
        f.write('/// <summary>기존</summary>\r\npublic class A\r\n{\r\n    // keep me\r\n    int x = 1;\r\n}\r\n'.encode('utf-8'))
    new = os.path.join(tmp, 'New.cs')
    repo = os.path.join(tmp, 'repo')
    make_repo(repo)
    in_repo = os.path.join(repo, 'Assets', 'X.cs')

    def edit(old, new_text, **kw):
        return hook('Edit', dict(file_path=existing, old_string=old, new_string=new_text, **kw))

    def write(path, content):
        return hook('Write', dict(file_path=path, content=content))

    cases = [
        ('줄 주석 추가', edit('    int x = 1;', '    int x = 1;\n    // why'), 'deny'),
        ('/// 추가', edit('public class A', '/// <summary>B</summary>\npublic class A'), 'deny'),
        ('/* */ 추가', edit('    int x = 1;', '    int x = /* 2 */ 1;'), 'deny'),
        ('줄 끝 주석 추가', edit('    int x = 1;', '    int x = 1; // t'), 'deny'),
        ('문자열 속 URL', edit('    int x = 1;', '    string u = "http://a.b/c";'), 'allow'),
        ('verbatim·보간 문자열 속 //', edit('    int x = 1;', '    string p = @"C:\\a\\" + $"{x}//y" + @"q""//""";'), 'allow'),
        ("문자 '\"' 뒤 문자열", edit('    int x = 1;', "    char q = '\"'; string s = \"//no\";"), 'allow'),
        ("문자 '\"' 뒤 주석", edit('    int x = 1;', "    char q = '\"'; // yes"), 'deny'),
        ('이스케이프 따옴표 뒤 //', edit('    int x = 1;', '    string s = "a\\"//b";'), 'allow'),
        ('기존 주석 유지하며 수정', edit('    // keep me\n    int x = 1;', '    // keep me\n    int x = 2;'), 'allow'),
        ('기존 주석 삭제', edit('    // keep me\n', ''), 'allow'),
        ('기존 /// 유지하며 수정', edit('/// <summary>기존</summary>\npublic class A', 'public sealed class A'), 'allow'),
        ('old 못 찾음 + 추가', edit('nope();', 'nope(); // c'), 'deny'),
        ('old 못 찾음 + 유지', edit('nope(); // c', 'nope2(); // c'), 'allow'),
        ('빈 old 로 생성', edit('', 'class B {} // c'), 'deny'),
        ('replace_all 주석 무관', edit('x', 'y', replace_all=True), 'allow'),
        ('새 파일 + 주석', write(new, 'class N { } // c\r\n'), 'deny'),
        ('새 파일 깨끗', write(new, 'class N { }\r\n'), 'allow'),
        ('파일 통째 재작성 유지', write(existing, '/// <summary>기존</summary>\npublic class A\n{\n    // keep me\n    int x = 9;\n}\n'), 'allow'),
        ('파일 통째 재작성 추가', write(existing, '/// <summary>기존</summary>\npublic class A\n{\n    // keep me\n    // new\n    int x = 9;\n}\n'), 'deny'),
        ('.cs 아닌 파일', write(os.path.join(tmp, 'a.py'), '# hi\n// x'), 'allow'),
        ('MultiEdit 추가', hook('MultiEdit', dict(file_path=existing, edits=[
            dict(old_string='int x = 1;', new_string='int x = 2;'),
            dict(old_string='public class A', new_string='public class A // z')])), 'deny'),
        ('SC 구역 표식', write(new, 'class M\n{\n    //==== Public ====\n    //==== Event ====\n    //==== Private ====\n    //==== Protected Override ====\n}\n'), 'allow'),
        ('임의 구역 표식', write(new, '//==== 아레나 ====\nclass M {}\n'), 'deny'),
        ('TDS 표식', write(new, 'partial class Hero {} // TDS: Hero.Party.cs\n'), 'allow'),
        ('HEAD 에 있는 주석 이동', write(in_repo, f'class X\n{{\n    {KNOWN}\n    float t;\n}}\n'), 'allow'),
        ('저장소 안 새 주석', write(in_repo, 'class X\n{\n    // 완전히 새로 쓴 설명 zq81\n    float t;\n}\n'), 'deny'),
        ('HEAD 주석 + 새 주석', write(in_repo, f'{KNOWN}\n// 새 설명 zq82\nclass X {{}}\n'), 'deny'),
        ('저장소 밖이면 HEAD 주석도 차단', write(new, f'{KNOWN}\nclass M {{}}\n'), 'deny'),
        ('새 /// 블록', write(new, '/// <summary>\n/// 새 설명 블록 zq83\n/// </summary>\nclass M {}\n'), 'deny'),
        ('글자 없는 주석만', write(new, '//\n///\n/// <summary>\n/// </summary>\nclass M {}\n'), 'allow'),
    ]
    shutil.rmtree(tmp, ignore_errors=True)
    failed = [(name, got, want) for name, got, want in cases if got != want]
    for name, got, want in failed:
        print(f'FAIL {name}: {got} (기대 {want})')
    print(f'{len(cases) - len(failed)}/{len(cases)} 통과')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
