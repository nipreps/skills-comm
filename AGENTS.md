# AGENTS.md

Operating guide for LLM agents working in **skills-comm**, a community collection of
neuroimaging skills. Start with the [README](README.md) for what the project is and how
it's organized.

This file is intentionally minimal. Read the relevant sibling file for the task at hand:

- **[README.md](README.md)** — project overview, repo layout, skill anatomy.
- **[CLAUDE.md](CLAUDE.md)** — architecture and conventions for working *inside* this repo
  (where things live, how a skill is structured, how to validate one).
- **[CONTRIBUTING.md](CONTRIBUTING.md)** — the human-facing procedure to submit a skill
  (issue first, structure, testing, review).
- **[AGENTS_CONTRIBUTING.md](AGENTS_CONTRIBUTING.md)** — how an agent should prepare a
  contribution: PR title/body structure, documentation requirements, self-checks.
- **[AGENTS_GIT.md](AGENTS_GIT.md)** — commit, branch, and PR conventions (conventional
  commits, terse messages).

When editing or authoring a *skill*, also read that skill's own `SKILL.md` and any
`AGENTS.md` it ships. Neurodesk + Lmod + SLURM is the primary target. Skills that
support container/pod runtimes must state the fallback explicitly: keep work in a
retained script, use the scheduler when available, and otherwise run in the
foreground within enforced pod limits while recording command, versions, exit status,
and logs. Never invent scheduler evidence or infer host resources from a pod.
