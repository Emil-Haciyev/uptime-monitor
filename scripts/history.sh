#!/usr/bin/env bash
# Keep data/status.json on a separate "data" branch that always has one commit,
# so automatic updates never fill the history of main.
set -euo pipefail

case "${1:-}" in
  load)
    mkdir -p data
    code=0
    git ls-remote --exit-code --heads origin data > /dev/null || code=$?
    if [ "$code" -eq 0 ]; then
      git fetch --depth=1 origin data
      git show FETCH_HEAD:status.json > data/status.json
    elif [ "$code" -eq 2 ]; then # 2 means the branch does not exist
      echo "No history yet, starting fresh"
    else # a network error must not look like an empty history
      exit "$code"
    fi
    ;;
  save)
    export GIT_AUTHOR_NAME="github-actions[bot]" GIT_COMMITTER_NAME="github-actions[bot]"
    export GIT_AUTHOR_EMAIL="41898282+github-actions[bot]@users.noreply.github.com"
    export GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
    blob=$(git hash-object -w data/status.json)
    tree=$(printf '100644 blob %s\tstatus.json\n' "$blob" | git mktree)
    commit=$(git commit-tree "$tree" -m "Update status")
    git push --force origin "$commit:refs/heads/data"
    ;;
  *)
    echo "Usage: history.sh load|save" >&2
    exit 1
    ;;
esac
