#!/usr/bin/env bash
# HEAD is the validated records commit on top of the checked-out main (HEAD^).
set -euo pipefail

primary=challenger/records
branch=$primary
compare="https://github.com/$GITHUB_REPOSITORY/compare/main..."
git fetch --no-tags --prune origin 'refs/heads/challenger/records*:refs/remotes/origin/challenger/records*'

tree=$(git rev-parse 'HEAD^{tree}')
if git show-ref --verify --quiet "refs/remotes/origin/$primary" &&
   ! git merge-base --is-ancestor "origin/$primary" HEAD^ &&
   [[ $(git rev-parse "origin/$primary^{tree}") != "$tree" ]]; then
  # Keep the pending PR intact. An identical retry should reuse its fallback branch.
  branch="challenger/records-$tree"
  echo "::warning::Preserving $primary; compare overlapping rounds before merging $branch."
  echo "[Pending records]($compare$primary) — review these before merging the new records." >> "$GITHUB_STEP_SUMMARY"
fi

if git show-ref --verify --quiet "refs/remotes/origin/$branch" &&
   [[ $(git rev-parse "origin/$branch^{tree}") == "$tree" ]]; then
  echo "Identical records already saved on $branch."
else
  # Never force a push: a competing update after fetch must not be overwritten.
  git push origin "HEAD:refs/heads/$branch"
fi
echo "[Open the records PR]($compare$branch?expand=1)" >> "$GITHUB_STEP_SUMMARY"
