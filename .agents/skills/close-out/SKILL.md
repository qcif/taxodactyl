---
name: close-out
description: Close out a branch before merge — update the spec, docs, fixed defects, changelog and task status for its changes, editing only spec/, docs/, tasks/ and README.md. Never commits or pushes; the user reviews, commits and pushes, then the closed-out label goes on the pull request. Use when the user says "close-out" or "close out task NN", and from speckit-implement when a task's close-out is with the code. Works for task branches and for branches without a task.
---

# Close-out

"Close-out" is one word for updating the spec, docs, fixed defects, changelog
and task status together, so that none of them is forgotten before a pull
request merges. The `closed-out` label on the PR records that it was done,
and `.github/workflows/close-out-check.yml` blocks merging until it is there.

Invocation examples:

- `$close-out` — close out the current branch.
- `$close-out task 15` — close out task 15 (in its task worktree).

## Rules

- Never commit or push. Leave the edits in the working tree for the user to
  review, commit and push.
- Change only `spec/`, `docs/`, `tasks/` and `README.md`. Close-out often runs
  after reviewers have agreed the code, and a code change would undo that
  agreement. If you find a code problem, stop, report it and don't add the
  label.
- Follow "Writing standards" in `AGENTS.md`: docs and README in plain
  language; the spec may stay technical.
- Don't run the `spec-review` skill. It is the CI alternative to this skill.

## 1. Set up

1. Follow `AGENTS.md`: check which branch you're on. For a task, work in the
   task's worktree (its record in `tasks/active.md` on main names it).
2. Find the task: from the argument (`task NN`) or a branch named `task-NN-*`,
   read `tasks/NN_*.md`. If there is no task, skip the "Task status" step.
3. Run `git status`. If there are uncommitted changes, stop and ask the user
   to commit or set them aside first, so the close-out edits are easy to
   review on their own.
4. Read `git log origin/main..HEAD`, `git diff origin/main...HEAD`, and in
   `spec/README.md` the table of where changes need spec and docs updates.

## 2. Spec

- **Task:** apply each spec item in the brief's `## Close-out` checklist.
  Check the planned wording against what the code now does. If they differ
  and it's unclear which is intended, ask the user. Don't guess.
- **No task:** work out which spec files need updating from the diff and the
  table in `spec/README.md`.
- Give new behaviour a new requirement ID (next unused number in that file).
  Never reuse an ID.

## 3. Docs

Update `docs/` and `README.md` for user-visible changes, in plain language
(`AGENTS.md`, "Docs and README"). Edit templates in `docs/src/`, not the
rendered HTML (`docs/README.md`).

## 4. Fixed defects

If the change fixes defects in `spec/defects.md`, delete each fixed row there
and in its module spec, and update the severity counts in the summary table.
Then `git grep` the defect ID across `spec/` and remove or correct every
reference. Where the text describes the defect or its fix, rewrite it to
describe current behaviour rather than history. Don't mark rows as fixed: git
history and the linked issue keep the record.

## 5. Changelog

Append one line to `tasks/changelog.md` (create it with a short heading if
missing):

- Task: `- <summary> (task <NN>_<short_name>, #<issue>)`
- No task: `- <summary> (<branch name>, #<PR or issue>)`

Write the summary as a release note for users or operators: what changed, not
how. Omit the number if there is none. Don't edit or reorder other lines.
Skip this step only for changes nobody outside the team would notice, and
say so in the report.

## 6. Task status (tasks only)

1. Tick each item in the brief's `## Close-out` checklist. For any item not
   done, write why next to it.
2. Make sure `## Outcomes` records the completed work, validation results,
   deviations and follow-ups (speckit-implement usually wrote it already).
3. Set `**Status:** done` and move the brief from `tasks/<NN>_<short_name>.md`
   to `tasks/completed/<NN>_<short_name>.md`.
4. Remove the task's entry from `tasks/active.md`.
5. In `tasks/todo.md`, remove items this task addressed. Add one item for
   each out-of-scope spin-off found during the work that no brief covers: what
   needs doing and why, the origin (`task NN_short_name`, issue) and the date.
   Leave unrelated items alone.
6. Update links to the moved brief. In specs, say `task NN_short_name` rather
   than linking to the task file.

## 7. Check and hand over

1. Check that only allowed paths changed (`git status --porcelain`). For a
   task, check the brief is in `tasks/completed/` with `**Status:** done`, is
   no longer in `tasks/active.md`, and that `tasks/changelog.md` has its line.
2. Don't commit or push. Tell the user what to review (`git diff`), and
   suggest a commit message: `Close-out: task <NN>_<short_name>` or
   `Close-out: <branch name>`.
3. Tell the user that once they have committed and pushed, the PR needs the
   `closed-out` label. If they say they've pushed and `gh` is available, offer
   to add it (`gh pr edit <number> --add-label closed-out`). Otherwise they
   add it on GitHub. Never add the label before the close-out changes are
   pushed.

## Merge conflicts

1. Check for merge conflicts with origin/main
2. If found, ask the user whether to resolve them or let the user fix it themselves.

## Report

Tell the user what was updated (spec files with requirement IDs, docs,
defects, changelog, task status), anything skipped and why, and the next
steps: review, commit, push, add `closed-out`. Remind them that if more code
changes are pushed after close-out, they should run close-out again: the
label stays on, so the check won't catch it.
