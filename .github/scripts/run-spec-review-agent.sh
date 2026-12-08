#!/usr/bin/env bash
# Runs an agent CLI on the spec-review skill, then fails if the agent changed
# anything other than spec/, docs/, tasks/ and README.md.
#
# Usage: run-spec-review-agent.sh pr <number> | weekly [<days>, default 7]
# Env:   SPEC_REVIEW_AGENT  copilot (default), claude or codex
#        SUMMARY_FILE       where to put the agent's summary
#        COPILOT_GITHUB_TOKEN (copilot: a personal fine-grained token with
#        "Copilot Requests", or the workflow token with copilot-requests:
#        write), ANTHROPIC_API_KEY (claude) or OPENAI_API_KEY (codex)
# See spec/deployment.md DEP-028.
set -euo pipefail

mode=${1:-}
case "$mode" in
  pr)     target="PR mode for pull request #${2:?pull request number required}, against origin/main" ;;
  weekly)
    days=${2:-7}
    if ! [[ "$days" =~ ^[1-9][0-9]*$ ]]; then
      echo "days must be a positive whole number, got '$days'" >&2
      exit 2
    fi
    target="weekly mode for the past ${days} days, on origin/main"
    ;;
  *)      echo "usage: $0 pr <number> | weekly [<days>]" >&2; exit 2 ;;
esac

agent_summary=spec-review-summary.md
prompt="Follow the instructions in .agents/skills/spec-review/SKILL.md in ${target}. \
You are running in CI: do not commit, push or run gh. \
Write your summary to ${agent_summary} in the repository root."

case "${SPEC_REVIEW_AGENT:-copilot}" in
  copilot)
    npx -y @github/copilot -p "$prompt" -s --no-ask-user \
      --allow-tool='read, write, shell(git log:*), shell(git diff:*), shell(git show:*), shell(git status:*), shell(git rev-parse:*), shell(git merge-base:*), shell(git ls-files:*)'
    ;;
  claude)
    npx -y @anthropic-ai/claude-code -p "$prompt" \
      --allowedTools "Read,Edit,Write,Glob,Grep,Bash(git log:*),Bash(git diff:*),Bash(git show:*),Bash(git status:*),Bash(git rev-parse:*),Bash(git merge-base:*),Bash(git ls-files:*)"
    ;;
  codex)
    npx -y @openai/codex exec --full-auto "$prompt"
    ;;
  *)
    echo "Unknown SPEC_REVIEW_AGENT '${SPEC_REVIEW_AGENT}': use copilot, claude or codex" >&2
    exit 2
    ;;
esac

if [ -f "$agent_summary" ]; then
  mv "$agent_summary" "$SUMMARY_FILE"
else
  echo "The spec-review agent did not write a summary." > "$SUMMARY_FILE"
fi

changed=$( { git diff --name-only; git ls-files --others --exclude-standard; } | sort -u)
not_allowed=$(grep -v -E '^(spec/|docs/|tasks/|README\.md$)' <<<"$changed" | grep -v '^$' || true)
if [ -n "$not_allowed" ]; then
  echo "::error::The agent changed files outside spec/, docs/, tasks/ and README.md, so nothing was committed:"
  echo "$not_allowed"
  exit 1
fi
