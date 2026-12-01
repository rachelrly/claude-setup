# claude-setup

Personal Claude Code setup.

| File | Goes in | What it does |
| --- | --- | --- |
| `CLAUDE.md` | `~/.claude/CLAUDE.md` | Working rules for every project |
| `skills/pr-description` | `~/.claude/skills/` | Short pull request descriptions: what changed, plus only what needs a person |
| `output-styles/reply-formatting.md` | `~/.claude/output-styles/` | Reply layout: answer first, then the branch, feature, outcome, question, answer and "needs your attention" footer |
| `plugins/reply-text-colors` | installed as a plugin | Text colors for the footer labels, and a blank line between action items |
| `plugins/triage` | installed as a plugin | `/triage`: what is running and what is ready for review in every project touched in the last 48 hours, most recent project last |
| `plugins/minimal-credit-mode` | installed as a plugin | Near the usage limit, Claude skips token-heavy extras and tells you what to check by hand. `/minimal-credit-mode on`, `off` or `auto` |

## What it looks like

`/triage`, for one project:

![The /triage dashboard for one project: the project name in cyan, each feature in purple, and each status in its own color](images/triage.svg)

A reply, with `reply-text-colors` and the Reply Formatting output style:

![A reply with the branch and feature in purples, the outcome in green, the question and answer in pinks and the attention block in yellow](images/reply-footer.svg)

The outcome line changes color with the result:

![DONE in green, UNSURE in yellow, FAILED in red](images/outcomes.svg)

## Install the plugins

At the prompt of a terminal session:

```
/plugin install reply-text-colors --marketplace rachelrly/claude-setup
/plugin install triage --marketplace rachelrly/claude-setup
/plugin install minimal-credit-mode --marketplace rachelrly/claude-setup
```

From a shell:

```
claude plugin install reply-text-colors --marketplace rachelrly/claude-setup
claude plugin install triage --marketplace rachelrly/claude-setup
claude plugin install minimal-credit-mode --marketplace rachelrly/claude-setup
```

`/triage` needs `python3`, and `gh` signed in to show pull request states.
