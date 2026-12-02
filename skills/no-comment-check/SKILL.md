---
name: no-comment-check
description: no-comment 훅(에이전트가 .cs 에 새 주석을 못 쓰게 막는 훅)이 실제로 효과가 있는지 확인할 때 사용한다. "주석 차단 잘 되고 있어?", "no-comment 작동해?", "주석 안 달리는지 확인해줘" 같은 요청에 해당한다.
---

# no-comment 효과 확인

1. 확인할 git 저장소 폴더(말이 없으면 현재 작업 폴더)에서 이 스킬의 Base directory 기준 `../../check_commits.py` 를 실행한다. `py` 가 없으면 `python` 으로 실행한다.
   - 예: `py "<Base directory>/../../check_commits.py" --since 2026-12-02`
   - 플러그인을 설치한 날짜를 알면 `--since <날짜>` 로 그 뒤 커밋만 본다. 모르면 인자 없이 최근 20개를 본다.
2. 마지막 줄 "커밋 N개 중 새 주석이 든 커밋 M개" 를 그대로 전한다. M 이 0 이면 훅이 작동하고 있다.
3. M 이 0 이 아니면 그 커밋과 주석 줄을 보여 준다. 훅은 Edit·Write 만 보므로 Bash 로 쓴 파일이거나, 플러그인 설치 전 커밋일 수 있다고 덧붙인다.
4. 훅이 걸려 있는지 자체를 물으면 `/hooks` 에 no-comment 의 PreToolUse 항목이 있는지 보라고 안내한다.
