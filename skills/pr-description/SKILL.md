---
name: pr-description
description: Write or update a pull request description. Use when creating a PR, pushing to a branch with an open PR, or when asked to update a PR.
---

Someone should understand the change, and what is risky about it, without opening the diff. Use as many words as that takes: a few sentences for a small change, up to about 300 words for a large one. Tables, images and the attribution footer do not count. Plain language. No emojis. No em dashes.

Write these parts in this order. The first is always there. Include each of the others whenever it applies, and leave it out when it does not. Never write "none".

1. **What changed and why.** No label. Start with one or two sentences on the change and the reason for it. Then explain each meaningful change in the code: what it did before, what it does now, and why. Name the function, file or endpoint when it helps. For a large change, use one short paragraph per change, each starting with a bold label.
2. **Data model:** every table, field, type, index, constraint or stored format added, changed or removed, and why. Use a table for the fields. Say whether there is a migration, what happens to existing data, and whether it can be undone.
3. **Security:** every change to sign-in, permissions, access rules, secrets, personal data, input checks, public endpoints or outside services. Say who can do or see what now that they could not before, or the reverse.
4. **Screenshots:** required whenever the change is visible in the frontend. Show the changed screen, with before and after when an existing screen changed.
5. **Before merging:** something I must do first, or something that breaks on merge.
6. **Look at:** the decision or file a human should judge.
7. **Not checked:** something that matters and was not tested or seen.

Screenshots never contain personal data: no real names, emails, photos, addresses, account details or customer records, and none in browser tabs, bookmarks or the address bar. Use seed data and capture only the page. Open each image and check it before uploading. If you cannot take or upload a clean one, say so under **Not checked** and give me the full path of any image to add by hand in your reply, not in the description.

Leave out: how you got there, lists of files, commands that were run, checks that passed, rejected approaches, and context for a future agent. Do not walk through the diff line by line. No headings and no collapsed sections.

Example:

Clicking a sentence in a draft now opens an editor that offers three rewrites. Before, changing one sentence meant regenerating the whole draft, which lost earlier edits.

**Saving.** `saveDraft` used to overwrite the draft's text. It now adds a row to `draft_versions`, so an earlier version can be restored.

**Data model:** a migration adds one table. Existing drafts are copied in as version 1. Undoing it loses every later version.

| Table | Field | Type | Why |
| --- | --- | --- | --- |
| `draft_versions` | `draft_id` | uuid | The draft this version belongs to |
| `draft_versions` | `body` | text | The full text at that version |

**Security:** the new `/rewrite` endpoint sends the sentence to the model provider. Only the draft's owner can call it.

**Screenshots:** the editor open on a sentence, with seed data. (image)

**Before merging:** run the migration.

**Not checked:** rewrites from a real model.

Keeping it current:
- The description always describes the whole branch as it is now. Never append.
- Rebuild it from `git diff <base>...HEAD`, then run `gh pr edit --body-file`.
- When rewriting, keep any attribution footer and any screenshots that are still accurate.
