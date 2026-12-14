#!/usr/bin/env bash
# Run every test in the repo, then summarize. Needs the Supabase stack running.
set -uo pipefail
cd "$(dirname "$0")"

logs=$(mktemp -d)
trap 'rm -rf "$logs"' EXIT
status=0

run() {
  local name=$1 dir=$2
  shift 2
  (cd "$dir" && "$@") 2>&1 | tee "$logs/$name"
  [ "${PIPESTATUS[0]}" -eq 0 ] || status=1
}

plain() {
  sed "s/$(printf '\033')\[[0-9;]*m//g" "$logs/$1"
}

# Sum the "<n> <word>" counts on summary lines.
count() {
  plain "$1" | grep -E "$2" | grep -oE "[0-9]+ ($3)" | awk '{s += $1} END {print s + 0}'
}

# Failing tests, one per line, as "path<TAB>line<TAB>test name".
failed_tests() {
  local path name line
  case $1 in
    pytest) plain pytest | sed -nE 's#^(FAILED|ERROR) ([^ ]+).*#\2#p' | sort -u |
      while read -r node; do
        path=session-logger-backend/${node%%::*} name=${node##*::}
        line=$(grep -nE "def ${name%%[*}\(" "$path" | head -1 | cut -d: -f1)
        printf '%s\t%s\t%s\n' "$path" "$line" "$name"
      done ;;
    vitest) plain vitest | sed -nE 's#^ *FAIL +(.+)$#\1#p' | sort -u |
      while read -r entry; do
        path=session-logger-frontend/${entry%% > *} name=${entry##* > }
        line=$(grep -nF -e "\"$name\"" -e "'$name'" -e "\`$name\`" "$path" 2>/dev/null | head -1 | cut -d: -f1)
        printf '%s\t%s\t%s\n' "$path" "$line" "$name"
      done ;;
    # Playwright lists failures under its "<n> failed" line, as "[project] › path:line:col › name".
    e2e) plain e2e | awk '/^ +[0-9]+ failed/ {f = 1; next} f && /^ +\[/ {print; next} {f = 0}' | sort -u |
      sed -E 's#^ +\[[^]]*\] › ([^:]+):([0-9]+):[0-9]+ › (.*[^ ─]) *─*$#session-logger-frontend/\1\t\2\t\3#' ;;
  esac | awk -F '\t' '{print "    " $1 ($2 ? ":" $2 : "") " › " $3}'
}

summarize() {
  local name=$1 line=$2
  echo "$name: $(count "$name" "$line" "failed|errors?") failures, $(count "$name" "$line" passed) passes"
  failed_tests "$name"
}

run pytest session-logger-backend uv run pytest
run vitest session-logger-frontend npm test
run e2e session-logger-frontend npm run test:e2e

echo
summarize pytest ' in [0-9.]+s'
summarize e2e '^ +[0-9]+ (passed|failed)'
summarize vitest '^ +Tests '
exit $status
