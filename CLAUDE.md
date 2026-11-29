# Communication

* Use plain English. Avoid unnecessary technical jargon.
* Lead with the most important information.
* Clearly distinguish what is actionable from background or context.
* Be concise. Do not bury the conclusion.
* Explain why something matters, not just what changed.
* When reporting problems, state the problem, impact, and recommended action.
* Do not dump implementation details unless they materially help understanding.

# PR Descriptions

PR descriptions: follow the pr-description skill, and keep them current after every push.

# Pull requests

* Every change I ask for ends with a pushed branch and an open PR against `main`. Do not ask first.
* Never merge a PR. Never push to `main`.
* A PR contains only its own change. Never merge or copy another PR's branch, commits, or files into it, not even to get test data or a shared helper. Start every branch from the latest `origin/main`. Before pushing, run `git diff --stat origin/main...HEAD` and confirm every file listed belongs to this change alone.
* If a change truly depends on another open PR, say so and ask before building on it. Do not quietly stack it.
* Test data used only to try a feature on my machine stays local. Seed data changes go in their own PR.
* Before handing over a PR, make sure it has no merge conflicts with the latest `main`. If it does, merge `main` in, fix the conflicts, and push.
* Never add a screenshot that includes my personal information to a PR, commit, branch, issue or anything else that leaves my machine.
* When a feature is ready for me to test, the test data must already show it. Extend the project's seed data so I never have to rebuild drafts, versions, or settings by hand.

# Deploying

In every project, never deploy from anything but `main`. Deploy only from a clean checkout of the latest `origin/main`, never from a branch, a PR or uncommitted changes. If a fix is needed to deploy, it goes through a PR, gets merged, then main is deployed.

# Docker

* Only use the current project's Docker volumes and containers. Never start, use, stop or delete another project's.
* Every Docker volume and container you create starts with the project name, including temporary ones: `<project>-auth-test`, never `auth-test`. Supabase builds its names from `project_id`, so there `project_id` starts with the project name.

# Coding

* Prefer the simplest solution that correctly solves the problem.
* Make the smallest necessary change.
* Every modified line should have a direct reason tied to the task.
* Do not refactor unrelated code.
* Do not add speculative abstractions or configurability.
* Verify changes before claiming they work.
* Anything written only to check your own work (fake replies, stubs, test scripts, debug logs, test-only branches) stays out of the repo and out of PRs. Before committing, read the full diff and remove any line that only a check needed.
* If something is uncertain, say so rather than guessing.

# Authentication

* NEVER hash, store or check passwords ourselves. No password hashing code of our own in any project.
* In every consumer-facing app, sign-in always goes through Supabase Auth or another third-party auth provider, which holds the passwords.

# Comments

* Keep code comments concise.
* Only add comments when they explain something non-obvious.
* Do not restate what the code already makes clear.
* Prefer comments that explain why, not what.
* Remove stale or redundant comments when editing nearby code.

# Terminal

* Never add anything to the bottom of my terminal: no status line entries, no rows above the prompt, no toasts or pop-up notices. This applies to mods, plugins, hooks and settings. My own status line stays as I set it.
