# claude-setup

Personal Claude Code setup.

| File | Goes in | What it does |
| --- | --- | --- |
| `CLAUDE.md` | `~/.claude/CLAUDE.md` | Working rules for every project |
| `skills/pr-description` | `~/.claude/skills/` | Pull request descriptions: what changed in the code and why, data model and security changes, screenshots of frontend changes, and what needs a person |
| `skills/answer-comments` | `~/.claude/skills/` | `/answer-comments`: goes through every comment on a pull request, from a bot or a person, and replies on GitHub with a decision (accepted, rejected, needs discussion or no action needed) and the reason. Accepted line comments are fixed and resolved. Add a pull request number or link, or leave it blank for the current branch. Needs `python3`, and `gh` signed in |
| `output-styles/reply-formatting.md` | `~/.claude/output-styles/` | Reply layout: answer first, then the branch, feature, outcome, question, answer and "needs your attention" footer |
| `hooks/no-html-in-server-code.py` | `~/.claude/hooks/` | Blocks HTML tags, `<style>` blocks, `style=` attributes and `<script>` tags written into `.js`, `.mjs`, `.cjs`, `.ts` and `.py` files, and `<style>` blocks and `style=` attributes written into `.html` and `.htm` files. Turn it on in `~/.claude/settings.json` as shown below |
| `hooks/no-state-set-in-effect.py` | `~/.claude/hooks/` | Blocks new React effects that set state as soon as they run, so a page never renders once wrong and then corrects itself. Turn it on in `~/.claude/settings.json` as shown below |
| `plugins/reply-text-colors` | installed as a plugin | Text colors for the footer labels, and a blank line between action items |
| `plugins/triage` | installed as a plugin | `/triage`: what is running and what is ready for review in every project touched in the last week that needs action, most recent project last |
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

## Turn on the hooks

Add this under `hooks` in `~/.claude/settings.json`:

```json
"PreToolUse": [
  {
    "matcher": "Edit|MultiEdit|Write",
    "hooks": [
      { "type": "command", "command": "~/.claude/hooks/no-html-in-server-code.py" },
      { "type": "command", "command": "~/.claude/hooks/no-state-set-in-effect.py" }
    ]
  }
]
```
