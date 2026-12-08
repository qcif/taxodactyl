---
name: spec-review
description: Bring spec/, docs/, README.md and the changelog up to date with code changes, for a pull request (PR mode, usually run in CI when the spec-review label is added) or for commits that reached main without a pull request (weekly mode). Also checks docs readability and flags code comments that break the writing standards in AGENTS.md.
---

# Spec review

This skill closes out changes that nobody closed out locally. It is the CI
counterpart of the `close-out` skill: use `close-out` when you are working on
the branch yourself, and this skill when an agent in CI does it for you (the
`spec-review` label on a PR) or for the weekly check of `main`.

Invocation examples:

- `$spec-review pr 381` — PR mode for pull request #381, compared with `origin/main`.
- `$spec-review weekly` — weekly mode on `origin/main`.
- `$spec-review weekly 30` — weekly mode for the past 30 days instead of 7.
- With no argument: PR mode for the current branch, compared with `origin/main`.

## What you may change

- Edit only `spec/`, `docs/`, `README.md` and `tasks/`. Never change code,
  tests, workflows, fixtures, baselines or `CONSTITUTION.md`. If a code change
  is needed, say so in the summary.
- In CI (the prompt says so): don't commit, push or run `gh`. The workflow
  fails if you changed any other path. Otherwise it puts your edits on the
  branch `spec-review-bot/pr-<N>` and opens a PR from it into the PR's branch,
  with your summary as its description. The author merges that PR to accept
  your suggestions or closes it to reject them. In weekly mode the workflow
  opens a PR into `main` instead. Write your summary to the file the prompt
  names.
- Locally: never commit or push; leave the edits for the user to review.
  Don't add the `closed-out` label; a reviewer adds it.

## 1. Find the changes

Read `AGENTS.md` ("Writing standards"), `spec/README.md` ("Keeping the spec
up to date", including the table of where changes need spec and docs
updates) and `CONSTITUTION.md`.

- **PR mode:** `git log origin/main..HEAD` and `git diff origin/main...HEAD`.
- **Weekly mode:** list commits that reached `main` in the past 7 days, or
  the number of days the prompt gives, without a pull request:
  - `git log --first-parent --since='<days> days ago' origin/main`.
  - Skip pull-request merges (`Merge pull request #N`), squash merges (a
    subject ending in `(#N)`) and this workflow's own commits
    (`Spec review: …`).
  - For any other merge commit (for example `Merge branch 'main' of …`),
    include the commits it brings in: `git log <merge>^1..<merge>`.
  - Also check task status on `main`: a brief in `tasks/completed/` or with
    `**Status:** done` must not be listed in `tasks/active.md`.

If there are no changes, say so in the summary and stop.

## 2. Bring spec, docs and changelog up to date

For each behaviour change, read the code and the spec files the table in
`spec/README.md` points to.

- **Spec.** Rewrite requirements the change affects so they describe the new
  behaviour. Give new behaviour a new requirement ID (the next unused number in
  that file; IDs are never reused). Keep the file's existing style.
- **Don't make wrong code look right.** If the change contradicts
  `CONSTITUTION.md`, or an existing requirement that looks deliberate, or looks
  like a bug, don't rewrite the spec to match. List it under "Needs a decision"
  with the requirement ID, what the spec says, what the code does, and why it
  matters.
- **Fixed defects.** If the change fixes a defect in `spec/defects.md`, delete
  its row there and in its module spec, and update the severity counts. Then
  `git grep` the ID across `spec/` and remove or correct each reference,
  describing current behaviour rather than history.
- **Docs.** Update `docs/` and `README.md` for user-visible changes. Follow the
  plain-language rules in `AGENTS.md`. Also re-read docs the changes touched,
  and fix any that a non-expert would struggle with.
- **Changelog.** If the change is user- or operator-visible and
  `tasks/changelog.md` has no line for it, append
  `- <what changed, as a release note> (<task NN_short_name or branch name>, #<PR or issue>)`.
  Don't edit or reorder other lines.
- **Task branch.** If the branch is `task-NN-*` and its brief hasn't been
  closed out, also do the "Task status" step of the `close-out` skill
  (`.agents/skills/close-out/SKILL.md`), and tick the brief's `## Close-out`
  checklist.

## 3. Check code comments (report only)

Check new and changed code against "Code comments" in `AGENTS.md`. Report,
with `path:line`:

- New Python functions without a docstring, and new Nextflow processes without
  a header comment.
- Comments that repeat what the code says, or describe the history of a line.
- Logic that is genuinely hard to follow and has no explanation.

Don't edit code. Leave this section out of the summary if there is nothing to
report.

## 4. Write the summary

Write in plain language for the PR's reviewers, in this shape:

```markdown
## Spec review — PR #<N>            (or: week to <YYYY-MM-DD>)

**Changes reviewed:** <commits or a one-line description>

### Updated
- `spec/...` <REQ-ID>: <what changed and why>
- `docs/...`: <what changed>

### Needs a decision
- <REQ-ID>: the spec says …; the code now does …; this matters because …

### Code comments
- `path:line`: <issue>

### No spec impact
- <change>: <why not>

**Next step:** review these suggestions. Merge this PR to accept them (edit it
first if you like) or close it to reject them. Then a reviewer adds the
`closed-out` label to PR #<N>.
```

In weekly mode, end with: **Next step:** review and merge this PR into `main`.

Leave out empty sections. Don't claim the spec now fully matches the code;
say what you checked.
