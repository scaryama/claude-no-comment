cd "${0%/*}" || exit 1
for py in py python; do
  if "$py" -c 'import sys; sys.exit(sys.version_info < (3, 7))' </dev/null >/dev/null 2>&1; then
    exec "$py" no_comment_hook.py
  fi
done
echo "no-comment: Python 3.7 이상을 찾지 못해 주석 검사를 건너뜁니다. python.org 에서 설치(스토어 말고)한 뒤 Claude Code 를 다시 시작하세요." >&2
exit 1
