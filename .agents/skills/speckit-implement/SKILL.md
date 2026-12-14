---
name: "speckit-implement"
description: "Execute a repository task brief in an isolated Git worktree, with active/completed task lifecycle tracking."
metadata:
  author: "github-spec-kit"
  source: "templates/commands/implement.md"
---


## User Input

```text
$ARGUMENTS
```

You **MUST** consider the user input before proceeding (if not empty).

## Repository Customization (local)

The repository does not use feature-local Spec Kit `tasks.md` files for active
implementation. This skill is customized to follow the repository task
workflow used by `qcif/daff-mito-assembly`:

- Read a numbered task brief from `tasks/<NN>_<short_name>.md`.
- Create a dedicated Git worktree and branch before modifying code, or reuse
  the task's existing branch and worktree when continuing it.
- Record the task ID, branch, and worktree in `tasks/active.md` on the main
  worktree.
- Once a task branch exists, keep its brief revisions, testing decisions,
  implementation outcomes and lifecycle changes on that branch. Its brief is
  the authoritative version until merge; do not maintain a second version on
  `main`. Main retains only the branch/worktree tracking entry.
- Write code to "Writing standards" in `AGENTS.md`.
- Close out the task (spec, docs, fixed defects, changelog and task status)
  with the `close-out` skill, at the time the brief's `**Close-out:**` field
  says: `with-code` (straight after the code) or `after-code-review` (the user
  runs it once reviewers agree the code). See "Task completion and handoff".
- The main worktree may retain its branch/worktree record pending merge; this
  must not leave the completed task marked active in the task worktree.

The generic Spec Kit `tasks.md`/feature-directory workflow below is retained
only as compatibility context and is superseded by these local instructions
when the repository has a top-level `tasks/` directory.

## Pre-Execution Checks

**Check for extension hooks (before implementation)**:
- Check if `.specify/extensions.yml` exists in the project root.
- If it exists, read it and look for entries under the `hooks.before_implement` key
- If the YAML cannot be parsed or is invalid, do not skip silently: tell the user that `.specify/extensions.yml` could not be read (include the parser error) and that no hooks were checked, including any mandatory (`optional: false`) hooks registered there, then continue normally
- Filter out hooks where `enabled` is explicitly `false`. Treat hooks without an `enabled` field as enabled by default.
- For each remaining hook, do **not** attempt to interpret or evaluate hook `condition` expressions:
  - If the hook has no `condition` field, or it is null/empty, treat the hook as executable
  - If the hook defines a non-empty `condition`, skip the hook and leave condition evaluation to the HookExecutor implementation
- When constructing command invocations from hook command names, replace dots (`.`) with hyphens (`-`). For example, `speckit.git.commit` → `$speckit-git-commit`.
- For each executable hook, output the following based on its `optional` flag:
  - **Optional hook** (`optional: true`):
    ```
    ## Extension Hooks

    **Optional Pre-Hook**: {extension}
    Command: `/{command}`
    Description: {description}

    Prompt: {prompt}
    To execute: `/{command}`
    ```
  - **Mandatory hook** (`optional: false`):
    ```
    ## Extension Hooks

    **Automatic Pre-Hook**: {extension}
    Executing: `/{command}`
    EXECUTE_COMMAND: {command}

    Wait for the result of the hook command before proceeding to the Outline.
    ```
    After emitting the block above you MUST actually invoke the hook and wait for it to finish before continuing. Run it the same way you would run the command yourself in this agent/session (the invocation may differ from the literal `{command}` id shown above, e.g. a skills-mode agent runs it as `/skill:speckit-...` or `$speckit-...`). Emitting the block alone does not run the hook.
- If no hooks are registered or `.specify/extensions.yml` does not exist, skip silently

## Outline

1. Inspect `git status`, `tasks/active.md`, and `tasks/todo.md` from the main
   worktree. If there are substantial unrelated uncommitted changes, report
   them and ask whether to proceed before creating a worktree.

2. Resolve the requested task from `$ARGUMENTS`. Accept a task number or the
   numbered task filename. Check `tasks/active.md`, `git worktree list` and
   existing branches before choosing which checkout's brief to read.

   - **First implementation, no task branch yet:** read the matching
     `tasks/<NN>_*.md` on main. Set a planned task to `**Status:** active`,
     add its entry to `tasks/active.md`, and commit only the task brief and
     your index changes on main before creating the task branch. This is a
     one-time setup step, not a requirement for every implementation invocation.
   - **Continuing an existing task:** read and update the brief in its task
     worktree. Preserve its outcomes and previously agreed decisions. Do not
     commit new scope, revised plans or status changes to the main copy, even
     if the invocation starts from main or asks to implement recent changes.

   Read `tasks/todo.md` in the chosen checkout. If the task takes on a spin-off,
   record that in its brief and update the task branch's todo file.

   If newer brief edits already exist on main, inspect both versions before
   continuing. Integrate committed changes into the task branch with Git
   history preserved (normally by merging main), resolving the brief so it
   retains both new requirements and implementation evidence. Do not copy the
   brief or replay a patch onto the task branch while leaving independent
   edits to the same sections on main. For uncommitted edits on main, transfer
   the intended revision to the task branch and remove only that duplicate
   edit from main after verifying preservation; leave unrelated work intact.
   Ask for clarification only when the intended content or ownership is unclear.

3. Reuse the existing task worktree when continuing a task. If its branch exists
   without a worktree, attach a worktree to that branch. Do not create a second
   branch merely because the task's preferred name is already in use.

   For a new task, create an isolated worktree before modifying implementation
   files. Use a branch
   named `task-<NN>-<short_name>` and a worktree under
   `.worktrees/task-<NN>-<short_name>`, for example:

   ```sh
   git worktree add .worktrees/task-03-remove-obsolete-metadata-schema \
     -b task-03-remove-obsolete-metadata-schema
   ```

   Use another sanitized name only if the preferred name belongs to unrelated
   work. After setup, make task-content edits only in the task worktree; the
   main tracking-entry update in step 4 is the exception.

4. In the main worktree, create or correct only this task's branch/worktree
   tracking entry in `tasks/active.md`. Leave an already-correct entry alone.
   Do not copy the updated task brief back to main:

   ```text
   - 03_remove_obsolete_metadata_schema branch:task-03-remove-obsolete-metadata-schema worktree:.worktrees/task-03-remove-obsolete-metadata-schema
   ```

5. In the task worktree, inspect the repository’s source specifications,
   implementation files, tests, and any task-specific preconditions. Do not
   require `.specify/feature.json`, `plan.md`, or feature-local `tasks.md`
   when the task is a repository-style brief under `tasks/`.

   Establish the lint baseline before implementation edits, following
   "Lint and review the diff" below. Read the brief's testing allocation and
   baseline-review limits; implementation does not authorize unapproved
   fixture promotion or reduced assertion coverage.

6. **Check checklists status** (if a relevant feature directory/checklists/
   exists):
   - Treat checklist markers as a read-only gate: scan checkbox state, report status, and ask before proceeding when needed; do NOT modify checklist files or markers
   - `checklists/requirements.md` is the built-in spec-quality checklist maintained by `$speckit-specify` and `$speckit-clarify`; custom checklists generated by `$speckit-checklist` are reviewer-owned requirements-quality review artifacts
   - For custom checklists, `[x]` means the reviewer determined the requirements-quality criterion is satisfied; it does NOT mean implementation work is complete
   - Scan all checklist files in the checklists/ directory
   - For each checklist, count:
     - Total items: All lines matching `- [ ]` or `- [X]` or `- [x]`
     - Checked items: Lines matching `- [X]` or `- [x]`
     - Unchecked items: Lines matching `- [ ]`
   - Create a status table:

     ```text
     | Checklist | Total | Checked | Unchecked | Status |
     |-----------|-------|---------|-----------|--------|
     | ux.md     | 12    | 12      | 0         | ✓ PASS |
     | test.md   | 8     | 5       | 3         | ✗ FAIL |
     | security.md | 6   | 6       | 0         | ✓ PASS |
     ```

   - Calculate overall status:
     - **PASS**: All checklists have 0 unchecked items
     - **FAIL**: One or more checklists have unchecked items

   - **If any checklist has unchecked items**:
     - Display the table with unchecked item counts
     - **STOP** and ask: "Some checklists have unchecked items. Do you want to proceed with implementation anyway? (yes/no)"
     - Wait for user response before continuing
     - If user says "no" or "wait" or "stop", halt execution
     - If user says "yes" or "proceed" or "continue", proceed to step 3

   - **If all checklists are checked**:
     - Display the table showing all checklists passed
     - Automatically proceed to step 3

7. Load and analyze the implementation context:
   - **REQUIRED**: Read the selected numbered task brief for the complete
     scope, preconditions, implementation, validation, and completion criteria
   - **REQUIRED**: Read plan.md for tech stack, architecture, and file structure
   - **IF EXISTS**: Read data-model.md for entities and relationships
   - **IF EXISTS**: Read contracts/ for API specifications and test requirements
   - **IF EXISTS**: Read research.md for technical decisions and constraints
   - **IF EXISTS**: Read .specify/memory/constitution.md for governance constraints
   - **IF EXISTS**: Read quickstart.md for integration scenarios

8. **Project Setup Verification**:
   - **REQUIRED**: Create/verify ignore files based on actual project setup:

   **Detection & Creation Logic**:
   - Check if the following command succeeds to determine if the repository is a git repo (create/verify .gitignore if so):

     ```sh
     git rev-parse --git-dir 2>/dev/null
     ```

   - Check if Dockerfile* exists or Docker in plan.md → create/verify .dockerignore
   - Check if .eslintrc* exists → create/verify .eslintignore
   - Check if eslint.config.* exists → ensure the config's `ignores` entries cover required patterns
   - Check if .prettierrc* exists → create/verify .prettierignore
   - Check if .npmrc or package.json exists → create/verify .npmignore (if publishing)
   - Check if terraform files (*.tf) exist → create/verify .terraformignore
   - Check if .helmignore needed (helm charts present) → create/verify .helmignore

   **If ignore file already exists**: Verify it contains essential patterns, append missing critical patterns only
   **If ignore file missing**: Create with full pattern set for detected technology

   **Common Patterns by Technology** (from plan.md tech stack):
   - **Node.js/JavaScript/TypeScript**: `node_modules/`, `dist/`, `build/`, `*.log`, `.env*`
   - **Python**: `__pycache__/`, `*.pyc`, `.venv/`, `venv/`, `dist/`, `*.egg-info/`
   - **Java**: `target/`, `*.class`, `*.jar`, `.gradle/`, `build/`
   - **C#/.NET**: `bin/`, `obj/`, `*.user`, `*.suo`, `packages/`
   - **Go**: `*.exe`, `*.test`, `vendor/`, `*.out`
   - **Ruby**: `.bundle/`, `log/`, `tmp/`, `*.gem`, `vendor/bundle/`
   - **PHP**: `vendor/`, `*.log`, `*.cache`, `*.env`
   - **Rust**: `target/`, `debug/`, `release/`, `*.rs.bk`, `*.rlib`, `*.prof*`, `.idea/`, `*.log`, `.env*`
   - **Kotlin**: `build/`, `out/`, `.gradle/`, `.idea/`, `*.class`, `*.jar`, `*.iml`, `*.log`, `.env*`
   - **C++**: `build/`, `bin/`, `obj/`, `out/`, `*.o`, `*.so`, `*.a`, `*.exe`, `*.dll`, `.idea/`, `*.log`, `.env*`
   - **C**: `build/`, `bin/`, `obj/`, `out/`, `*.o`, `*.a`, `*.so`, `*.exe`, `*.dll`, `autom4te.cache/`, `config.status`, `config.log`, `.idea/`, `*.log`, `.env*`
   - **Swift**: `.build/`, `DerivedData/`, `*.swiftpm/`, `Packages/`
   - **R**: `.Rproj.user/`, `.Rhistory`, `.RData`, `.Ruserdata`, `*.Rproj`, `packrat/`, `renv/`
   - **Universal**: `.DS_Store`, `Thumbs.db`, `*.tmp`, `*.swp`, `.vscode/`, `.idea/`

   **Tool-Specific Patterns**:
   - **Docker**: `node_modules/`, `.git/`, `Dockerfile*`, `.dockerignore`, `*.log*`, `.env*`, `coverage/`
   - **ESLint**: `node_modules/`, `dist/`, `build/`, `coverage/`, `*.min.js`
   - **Prettier**: `node_modules/`, `dist/`, `build/`, `coverage/`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`
   - **Terraform**: `.terraform/`, `*.tfstate*`, `*.tfvars`, `.terraform.lock.hcl`
   - **Kubernetes/k8s**: `*.secret.yaml`, `secrets/`, `.kube/`, `kubeconfig*`, `*.key`, `*.crt`

9. Parse the selected task brief and extract:
   - **Task phases**: Setup, Tests, Core, Integration, Polish
   - **Task dependencies**: Sequential vs parallel execution rules
   - **Task details**: ID, description, file paths, parallel markers [P]
   - **Execution flow**: Order and dependency requirements

10. Execute implementation following the task brief:
   - **Phase-by-phase execution**: Complete each phase before moving to the next
   - **Respect dependencies**: Run sequential tasks in order, parallel tasks [P] can run together
   - **Follow TDD approach**: Execute test tasks before their corresponding implementation tasks
   - **File-based coordination**: Tasks affecting the same files must run sequentially
   - **Validation checkpoints**: Verify each phase completion before proceeding

11. Implementation execution rules:
   - **Setup first**: Initialize project structure, dependencies, configuration
   - **Tests before code**: If you need to write tests for contracts, entities, and integration scenarios
   - **Core development**: Implement models, services, CLI commands, endpoints
   - **Integration work**: Database connections, middleware, logging, external services
   - **Polish and validation**: Unit tests, performance optimization
   - **Writing standards**: follow `AGENTS.md`. Aim for code that needs no
     comments, through clear names and a logical structure. Comment only as a
     last resort, where the logic is genuinely complicated and a docstring
     can't say it; never repeat the code or narrate a line's history. Give
     new Python functions a docstring and new Nextflow processes a short
     header comment.
   - Spec, docs, defect and changelog edits belong to close-out (see "Task
     completion and handoff"), not to this step.

12. Progress tracking and error handling:
   - Report progress after each completed task
   - Halt execution if any non-parallel task fails
   - For parallel tasks [P], continue with successful tasks, report failed ones
   - Provide clear error messages with context for debugging
   - Suggest next steps if implementation cannot proceed
   - **IMPORTANT** Record completed work, deviations, unresolved items, and
     validation results in an `## Outcomes` section at the bottom of the task
     brief. Do not invent checklist markers if the task brief does not use
     them.

13. Completion validation:
   - Verify all required tasks are completed
   - Check that implemented features match the original specification
   - Validate that tests pass and coverage meets requirements
   - Confirm the implementation follows the technical plan
   - Complete "Lint and review the diff" below before handoff
   - If a change in the workflow report is expected, you should render a new
     workflow report for the user to view, and tell them the path to it. You
     should do this by running the changed code to create the required outputs,
     followed by the `scripts/p6_report.py` script. The integration tests are
     a great way to run the full suite of Python scripts and produce a report
     without running the Nextflow workflow (this is a common use-case; see
     .vscode/launch.json).

Note: If the numbered task brief is missing or materially underspecified,
stop and report the missing information. Suggest `$speckit-tasks` only when a
new task brief is actually needed.

## Lint and review the diff

Apply this gate to the task's changed code and evidence before committing or
reporting implementation complete. Follow `AGENTS.md` and the brief's explicit
validation scope; avoid unrelated cleanup.

- **Lint before and after edits.** Use the repository's explicit lint policy
  and environment setup. If no Python policy exists, install flake8 in the
  task environment as needed and run `python -m flake8 --isolated <paths>`
  with default rules, including 79-character lines. Scope paths to affected
  files/modules, including changed tests. Run applicable language checks
  (including `nextflow lint <file>` for changed Nextflow files). Fix introduced
  findings; distinguish pre-existing findings without silently claiming a
  clean run. Do not relax configuration, add blanket suppressions or weaken
  assertions to pass. Report unavailable tools/checks explicitly. Do not run
  Python lint for a documentation-only change.
- **Review maintainability.** Inspect the complete task diff for import cycles
  hidden by local imports, unnecessary function-local standard-library imports,
  duplicated logic/constants, unexplained structural indexes or exceptions,
  and avoidable post-definition mutation of declarative configuration. Prefer
  existing helpers and clear dependency boundaries. Use named layout constants
  or a concise reason where needed. Local imports and mutation remain valid
  when justified; do not extract abstractions merely to satisfy a checklist.
- **Review fixtures and artifacts.** For substantial fixture growth, report
  before/after sizes and explain the coverage requiring the added data. Remove
  redundant storage only while preserving agreed semantics and provenance.
  Keep temporary audit output outside Git unless it has a defined consumer or
  lasting purpose. Sampling or truncating expected results is a coverage change
  requiring agreement, even if tests still pass. Honor the brief's separate
  approval requirements for real fixture/baseline changes.
- **Verify failure reporting where changed.** Missing configuration should name
  the affected input and a useful next action. CI summaries must account for
  every contributing suite and identify failures/errors, including unavailable
  or incomplete evidence, while retaining authoritative process exit status.
  Exercise relevant failure paths using the agreed test allocation.
- **Record evidence.** Include lint commands, scope, outcomes, pre-existing
  findings, review fixes and unresolved limitations in the brief's `Outcomes`.
  Run `git diff --check`. Passing tests alone does not satisfy this gate;
  unresolved required checks keep the task active. Manual acceptance remains
  separate from automated validation.

## Mandatory Post-Execution Hooks

**You MUST complete this section before reporting completion to the user.**

Check if `.specify/extensions.yml` exists in the project root.
- If it does not exist, or no hooks are registered under `hooks.after_implement`, skip to the Completion Report.
- If it exists, read it and look for entries under the `hooks.after_implement` key.
- If the YAML cannot be parsed or is invalid, do not skip silently: tell the user that `.specify/extensions.yml` could not be read (include the parser error) and that no hooks were checked, including any mandatory (`optional: false`) hooks registered there, then continue to the Completion Report.
- Filter out hooks where `enabled` is explicitly `false`. Treat hooks without an `enabled` field as enabled by default.
- For each remaining hook, do **not** attempt to interpret or evaluate hook `condition` expressions:
  - If the hook has no `condition` field, or it is null/empty, treat the hook as executable
  - If the hook defines a non-empty `condition`, skip the hook and leave condition evaluation to the HookExecutor implementation
- When constructing command invocations from hook command names, replace dots (`.`) with hyphens (`-`). For example, `speckit.git.commit` → `$speckit-git-commit`.
- For each executable hook, output the following based on its `optional` flag:
  - **Mandatory hook** (`optional: false`) — **You MUST emit `EXECUTE_COMMAND:` for each mandatory hook**:
    ```
    ## Extension Hooks

    **Automatic Hook**: {extension}
    Executing: `/{command}`
    EXECUTE_COMMAND: {command}
    ```
    After emitting the block above you MUST actually invoke the hook and wait for it to finish before continuing. Run it the same way you would run the command yourself in this agent/session (the invocation may differ from the literal `{command}` id shown above, e.g. a skills-mode agent runs it as `/skill:speckit-...` or `$speckit-...`). Emitting the block alone does not run the hook.
  - **Optional hook** (`optional: true`):
    ```
    ## Extension Hooks

    **Optional Hook**: {extension}
    Command: `/{command}`
    Description: {description}

    Prompt: {prompt}
    To execute: `/{command}`
    ```

## Task completion and handoff

When implementation, required validation, and mandatory hooks are complete,
finish the task lifecycle in the same dedicated worktree created for the task.
Resolve all paths below relative to that worktree, not the main checkout.

1. Verify the task's completion criteria other than close-out are satisfied.
   If required work or validation remains unresolved, keep the task active
   and report the blocker.
2. Update the task brief's `## Outcomes` section with completed work,
   validation results, deviations, and any separate follow-up tasks. Mark
   completed implementation checklist items where the brief uses them.
3. Commit the implementation and tests, with the brief's Outcomes, in the
   task worktree.
4. Read the brief's `**Close-out:**` field. If it is missing or pending, ask
   the user whether close-out should be done with the code or after code
   review, and record the answer in the brief.
5. Write a pull request description for reviewers from the brief's
   Outcomes. Write it in plain language for someone who hasn't read the
   brief, and keep it short. Use these headings:
   - **What changed and why**: the problem and the fix, in a few sentences.
   - **Main files**: the files a reviewer should read, with one line each.
   - **How it was tested**: the tests and checks run and their results,
     including any report rendered for this task.
   - **Review focus**: anything risky, any deviation from the brief, and
     anything left for a follow-up task.
   - `Closes #<issue>` on its own line.

   Use it as the description when you open the pull request. When the user
   opens it, print it in your reply so they can paste it.
6. **with-code:** run the `close-out` skill now, in the task worktree. It
   edits the spec, docs, fixed defects, changelog and task status, and leaves
   them uncommitted. Tell the user to review, commit and push them, open the
   pull request with the description from step 5 if there isn't one, and add
   the `closed-out` label.
7. **after-code-review:** set `**Status:** awaiting-close-out` in the brief
   (the task stays in `tasks/active.md`) and commit it. Push and offer to
   open the pull request in https://github.com/qcif/taxodactyl, with the
   description from step 5. Tell the user: "The close-out check on this PR
   will fail until it's closed out. Once reviewers agree the code, ask me to
   run close-out for task <NN>." Don't run close-out yourself in this mode.
8. Report the commits, branch, worktree, brief path, tests and close-out
   state to the user. Do not merge into main.
9. After the user merges the branch (locally or via PR), verify the main
   worktree reflects the completed lifecycle and remove any remaining
   tracking entry for this task from its `tasks/active.md`.

## Completion Report

Report final status with summary of completed work, branch/worktree location,
commit, validation, and merge handoff. If implementation is incomplete, keep
the task active and report the blocker rather than moving it to completed.

## Done When

- [ ] The selected numbered task brief is complete and contains an `Outcomes`
      section
- [ ] Implementation was performed in a dedicated branch/worktree, following
      "Writing standards" in `AGENTS.md`
- [ ] with-code: the `close-out` skill ran after successful validation, and
      the user was told to review, commit and push its edits and add the
      `closed-out` label
- [ ] after-code-review: the brief has `**Status:** awaiting-close-out`, and
      the user was told to run close-out once reviewers agree the code
- [ ] The pull request has, or the user received, a reviewer description
      written from the brief's Outcomes
- [ ] The user received the brief path and a merge handoff
- [ ] Applicable lint and final diff review are complete, with results and
      unresolved findings recorded in Outcomes
- [ ] Implementation validated against specification, plan, and test coverage
- [ ] Extension hooks dispatched or skipped according to the rules in Mandatory Post-Execution Hooks above
- [ ] Completion reported to user with summary of completed work
