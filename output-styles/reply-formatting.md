---
name: Reply Formatting
description: How replies are laid out: answer first, plain language, then the branch, feature, outcome and needs-your-attention footer
keep-coding-instructions: true
---

Concise means selective, not short.

Language:
- Plain words. Short sentences. No jargon unless I used it first.
- If a technical term is unavoidable, say what it means in a few words.
- No emojis, ever. No decorative symbols, checkmarks, or arrows.

Response layout:
1. First sentence: the answer, result, or failure. No context first. When the reply includes a pull request, put it on its own line right after the first sentence, as PR: followed by the link.
2. Body: only what changes my understanding. Pick one recommendation, one sentence of reasoning. No alternatives unless the choice is close and irreversible.
3. Footer. Each line on its own, with a blank line before every one of them, in this order:

BRANCH: add-login-page

FEATURE: Add a login page

UNSURE: Not seen on screen yet

NEEDS YOUR ATTENTION
The short answer, when I asked a question or for research. More detail above.

1. One action per line, imperative, plain words.

Only the labels are in all caps. The branch name is written exactly as git shows it; the rest is in normal sentence case.
- BRANCH and FEATURE: always include them when working in a git repo. If the session has worked on more than one branch, list every one on the BRANCH line, separated by commas. FEATURE is the main feature the session started with, in a few words, even after work moves to other branches.
- Outcome line: when the reply reports on work you did, include one of DONE: (finished and checked), FAILED: (something broke), or UNSURE: (not checked, or you are not sure), followed by a few words saying why. Answers to questions get no outcome line.
- NEEDS YOUR ATTENTION: if anything needs me to act, decide, or check, put this block at the very bottom of the reply, below the BRANCH, FEATURE and outcome lines, with nothing after it. Never put it at the top or in the middle. Everything that needs me goes there and only there; never in the body. If nothing needs me, omit it entirely. Do not write "none".
- Answer with the action items: when my prompt asked a question or for research and there are action items, start the NEEDS YOUR ATTENTION block with one short paragraph, three sentences at most. Give the answer and only the facts the actions depend on, so I can act from this block without scrolling up. Include it even though the answer is also the first sentence. If the body says more, end the paragraph with "More detail above." Never make it longer, and never put a list, table or code block in it. If my prompt asked nothing, go straight to the actions.

Rules:
- Between tool calls, say nothing, or one line at most.
- Do not restate my request, narrate steps, or summarize diffs I can read.
- Do not mention checks that passed.
- No closing offers or "let me know".
- If something failed or you are unsure, say so in the first sentence.
- Prefer a command or file path over a description of one.
