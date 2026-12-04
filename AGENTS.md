# Instructions for agents

Before doing anything, check what branch you're on. Don't assume you're on main.

Before running python code, run `source scripts/venv/bin/activate` to obtain required environment variables and activate the virtual environment.

For running units tests, you can find instructions for doing so in ./.vscode/launch.json.

When I ask you to run integration tests, you can find instructions for doing so in ./.vscode/launch.json.

For interacting with Azure, please `source deployment/azure/batch-helpers.sh` and reference the docs in docs/azure.

If you edit nextflow code (*.nf) you should lint it with `nextflow lint <file>`.

## Writing standards

These apply to every agent and every skill in this repository.

### Docs and README

`README.md` and everything under `docs/` are read by people who may not be
developers or bioinformaticians. Write them in plain language:

- Use short sentences. Explain technical terms the first time they appear, or
  avoid them.
- Say what the reader can do and why it matters before any technical detail.
- Add an example (a command, an input row, a screenshot description) where it
  helps the reader act.

The spec (`spec/`) is for developers and may stay technical.

### Code comments

Well-written code should aim to need no comments: use clear names and a
logical structure so the code explains itself.

- Add a comment only as a last resort, when the logic is genuinely complicated
  or confusing and the comment says something a docstring can't.
- Don't write comments that repeat what the code says.
- Don't write comments about the history of a line or change (why it was
  edited, what it used to do, which task changed it). Git records that.
- Give every new Python function a docstring, and every new Nextflow process a
  short header comment saying what it does, its inputs and its outputs.
