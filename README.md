# no-comment

Claude Code 에이전트가 C# 파일(`.cs`)에 **새 주석**을 쓰지 못하게 막는 플러그인입니다. Windows 전용입니다.

에이전트가 Edit·Write 로 `.cs` 를 고치기 직전에 고치기 전과 후의 주석을 비교합니다. 새 주석이 있으면 쓰기를 막고 그 주석을 에이전트에게 돌려줍니다. 에이전트는 주석을 빼고 다시 씁니다. 사람이 IDE 에서 고치는 코드에는 영향이 없습니다.

## 준비물
Windows, [Git for Windows](https://git-scm.com/download/win), Python 3.7 이상([python.org](https://www.python.org/downloads/) 설치, 스토어 판 말고). 확인: `py --version`

## 명령 (주석을 막을 저장소 폴더에서 실행, 적용은 Claude Code 재시작 후)
```
설치     claude plugin install no-comment --marketplace scaryama/claude-no-comment --scope local
업데이트 claude plugin update no-comment@no-comment --scope local
끄기     claude plugin disable no-comment@no-comment --scope local     (다시 켜기: enable)
제거     claude plugin uninstall no-comment@no-comment --scope local
```
`--scope local` 은 그 폴더(clone)에만 겁니다. clone 이 여럿이면 clone 마다 설치·업데이트합니다.

설치 확인: Claude Code 에서 `/hooks` 를 열면 PreToolUse 아래에 no-comment 의 `run.sh` 항목이 보입니다.

## 막는 것과 통과하는 것
- 막음: 새로 넣은 `//`, `///`, `/* */` 주석(문자열 안의 `//` 는 주석이 아님)
- 통과
  - 이미 있던 주석(그대로 두거나 지운 경우)
  - git HEAD 의 `.cs` 어딘가에 같은 글이 있는 주석(코드를 다른 파일로 옮긴 경우)
  - 구역 표식 `//==== Public|Event|Private|Protected|Protected Override ====`
  - `// TDS: ` 로 시작하는 표식
  - 글자 없는 주석(`//`, `/// <summary>` 처럼 태그만 있는 줄)

## 한계
- Bash(sed·heredoc·python)로 쓴 파일은 보지 않습니다.
- Python 을 못 찾으면 편집마다 훅 오류 한 줄이 뜨고 검사는 건너뜁니다(편집은 막지 않음).

## 파일
| 파일 | 하는 일 |
|---|---|
| `hooks/hooks.json` | Edit·Write 직전에 `run.sh` 실행 |
| `run.sh` | Python 3 을 찾아 `no_comment_hook.py` 실행 |
| `no_comment_hook.py` | 판정 규칙 |
| `test_no_comment_hook.py` | 판정 테스트 31건 (`py test_no_comment_hook.py`) |
| `check_commits.py` | 내 최근 커밋에 새 주석이 들어갔는지 센다 |
| `skills/no-comment-check/SKILL.md` | 에이전트가 "주석 차단 잘 되고 있어?" 질문에 `check_commits.py` 로 답하게 하는 안내 |
| `.gitattributes` | `run.sh` 가 CRLF 로 받아져 깨지지 않게 줄바꿈을 LF 로 고정 |
