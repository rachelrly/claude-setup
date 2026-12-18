---
name: pr-description
description: Write or update a pull request description. Use when creating a PR, pushing to a branch with an open PR, or when asked to update a PR.
---

At most 60 words, not counting images, the schema table and the attribution footer. Plain language. No emojis. No em dashes.

The whole description is one or two sentences on what the code does now that it did not do before, and why. Then only the lines below that apply, one sentence each, in this order. Most PRs need none.

**Before merging:** something I must do first, or something that breaks on merge.
**Look at:** the one decision or file a human should judge.
**Not checked:** something that matters and was not tested or seen.

Add screenshots when the change is visible. Add a table of only the added or changed fields when a data model changes.

Leave out everything else: how you got there, file lists, what was run, checks that passed, rejected approaches, and context for a future agent. No headings, no bullets, no collapsed sections. If it doesn't fit, cut it. Don't compress it.

Example:

Clicking a sentence in a draft now opens an editor that asks the model for three rewrites. Saving writes a new version instead of overwriting the draft.

**Not checked:** rewrites from a real model.

Keeping it current:
- The description always describes the whole branch as it is now. Never append.
- Rebuild it from `git diff <base>...HEAD`, then run `gh pr edit --body-file`.
- When rewriting, keep any attribution footer already in the description.
