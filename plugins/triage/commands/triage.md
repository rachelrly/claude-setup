---
description: Show what is running and what is ready for review in every project touched in the last week that needs action
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/triage-data.py" *)
model: sonnet
---

Below are the Claude Code sessions from the last week that are running or may need something from me, grouped by project, with every open pull request in those projects whatever its age. Projects come oldest first, so the most recent project ends up at the bottom, next to the prompt.

!`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/triage-data.py" "${CLAUDE_SESSION_ID}"`

Turn it into a triage dashboard. Use only the data above; do not run tools. This reply is the dashboard only: no opening sentence, no closing line, and no BRANCH, FEATURE or outcome footer of your own.

An item is one piece of work: a branch and its pull request. Use the branch named in the data, which comes from the session's own reply footer, not the folder's checked-out branch. One branch is one item, even when several sessions worked on it.

If the data above was cut off (it says "Output too large"), reply only: INFO: /triage has too much data to read, so nothing is shown.
If the data says no projects need action, reply only with that line, after INFO:.
Leave out a project completely, name and count lines included, when it has no items to show.
If the data has a left out line, end with it, after INFO:.

For each project, in project order from the data, show:
1. The project line, then the pull request count line and the agent count line, copied from the data.
2. Every item still running (live status busy), most recently started first.
3. The 3 items that finished most recently and still need something from me: an open pull request, or work not yet in one. Leave out items whose pull requests are all merged or closed.
4. Every other open pull request that is not a draft, whatever its age, oldest first.

Lay out each project exactly like this, with a blank line before every PROJECT line and between items:

PROJECT: my-app
INFO: 9 PRs open, 2 in draft
INFO: 1 agent working on this project

FEATURE: #75 Add a dark mode
RUNNING: Running, started 14m ago in my-app-60
BRANCH: dark-mode
PR: https://github.com/owner/repo/pull/75

FEATURE: #74 Search notes by title
DONE: Ready for review, finished 2m ago
BRANCH: add-search
PR: https://github.com/owner/repo/pull/74

FEATURE: #61 Export notes as PDF
UNSURE: Needs work, merge conflicts with main
BRANCH: pdf-export
PR: https://github.com/owner/repo/pull/61

Rules for the lines:
- Each label is hidden on screen. Write them exactly as above, in this order: FEATURE, status, BRANCH, PR.
- FEATURE is the pull request number and its title exactly as written, like #75 Add a dark mode. Every item with a pull request starts with its number. With no pull request, it is the feature in the data, in a few words, in sentence case, with no number.
- BRANCH is the branch exactly as written.
- One status line, starting with its state: RUNNING: Running, DONE: Ready for review, UNSURE: Needs work, or FAILED: Stopped. Then a comma, which ends the colored part, and a few words: when it started or finished, the session name for running items, and for Needs work or Stopped, what is wrong.
- PR is the pull request link. Leave the line out when there is none.
- Plain words, no emojis, no tables, no bullets or numbering, no other lines.
