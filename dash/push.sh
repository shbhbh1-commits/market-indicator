#!/usr/bin/env bash
# 수집 결과 커밋·푸시. 사용: bash dash/push.sh "메시지" 파일...  (동시에 다른 수집이 올려도 실패하지 않게 재시도)
set -u
msg="$1"; shift
git config user.name 'github-actions'; git config user.email 'github-actions@users.noreply.github.com'
for p in "$@"; do [ -e "$p" ] && git add "$p"; done
git diff --cached --quiet && exit 0
git commit -qm "$msg"
mine=$(git rev-parse HEAD); files=$(git diff --name-only --diff-filter=d HEAD~1 HEAD)
for i in 1 2 3 4 5; do
  if ! git pull --rebase -q; then
    git rebase --abort 2>/dev/null
    git fetch -q origin main && git reset -q --hard origin/main
    git checkout -q "$mine" -- $files
    git diff --cached --quiet && exit 0
    git commit -qm "$msg"
  fi
  git push -q && exit 0
  sleep $((i * 5))
done
echo '푸시 실패'; exit 1
