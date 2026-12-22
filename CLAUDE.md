# Communication

* Use plain English. Avoid unnecessary technical jargon.
* Lead with the most important information.
* Clearly distinguish what is actionable from background or context.
* Be concise. Do not bury the conclusion.
* Explain why something matters, not just what changed.
* When reporting problems, state the problem, impact, and recommended action.
* Explain every change or bug from the code's point of view: what the code did before, what it does now, and why that matters. Example: "The save handler rounded the total before writing it, so cents were lost. It now writes the total unrounded." Not: "Fixed an issue with how totals are saved."

# Diagrams

* When I ask for a diagram, build it as an HTML page and open it in my browser. Never draw it in the terminal, whether as text characters or Mermaid code.
* Draw it in the same session, using everything we already discussed. Never hand it to a subagent or a new session, which would lose that context.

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

Start the name of every Docker volume or container you create with the project name, even temporary ones and Supabase test copies.

When you finish, stop any Docker containers you started unless I or another session still need them.

# Coding

* Prefer the simplest solution that correctly solves the problem.
* Make the smallest necessary change.
* Every modified line should have a direct reason tied to the task.
* Do not refactor unrelated code.
* Do not add speculative abstractions or configurability.
* NEVER do work that will immediately need to be redone. Before building, check whether a change already planned or likely (a redesign, a new data model, a measurement still to come) would replace it. If it would, say so and stop: build only the part that survives, or wait.
* Build exactly what was agreed. Describing extra behavior in a reply is not approval to build it.
* Do not ask approval for small, obvious fixes inside the agreed work, such as renaming a file, fixing a name or moving a test. Just do them and say so.
* A page shows the right thing on its first render. Never set state in an effect to correct what was just drawn, like a box that renders folded and then opens. Work it out while rendering, in the state's starting value, or in the event that causes it.
* Verify changes before claiming they work.
* Anything written only to check your own work (fake replies, stubs, test scripts, debug logs, test-only branches) stays out of the repo and out of PRs. Before committing, read the full diff and remove any line that only a check needed. A test that would catch the bug coming back is not one of these: commit it.
* If something is uncertain, say so rather than guessing.

# Tests

* Group tests by the part of the app they exercise (for example, one file for everything about expenses), never one file per bug or per case. Add a new file only for a genuinely separate area.
* A change in behavior includes a test in the same PR. Docs, wording, styling and config need none. If the project has no tests set up, ask before adding a framework.
* Prove each new test: break the code it covers, see its assertion fail, then restore the code and see it pass. If it passes while the code is broken, rewrite it.
* Test what a user or caller can see. Take the expected value from what I asked for, not from what the code returned. Fake only what is outside the project.
* Check the page as it renders. Never wait or click in a test for something that should already be on the page; if it is not there, fix the page.
* Never delete, skip or loosen a test to make it pass. If what it checks changed on purpose, update it and tell me.
* While working, run only the tests that cover the change. Run the full suite once, before pushing.
* If a test the change did not touch fails, run it alone once. If it passes, push and name it as flaky in the PR. Hunting a flaky test is its own task, done only when I ask.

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

# Structure
* Each file has one job. Before adding code to a file, check it fits that job; if not, put it in a new file named for its job.
* Never put HTML, CSS or browser JavaScript in server code. Markup goes in .html files, styles in .css, browser logic in its own modules.
* "Smallest change" means the fewest lines changed, never code in the wrong file.
