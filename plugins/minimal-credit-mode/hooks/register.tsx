import type { EngineInterface, Register } from 'claude-code'

const LIMIT = 85

const NAMES: Record<string, string> = { five_hour: '5-hour', seven_day: 'weekly', spend_limit: 'spend' }

const SKIPS = 'Claude will skip screenshots, browser checks, subagents, web research and review passes, and tell you what to check by hand.'

const RULES = `Save tokens from here on. The person would rather check things by hand than have you spend tokens checking them.

- Make the change that was asked for and nothing extra.
- Skip screenshots, recordings, browser checks, subagents, web research, code review passes, and artifacts. If the person asks for one by name, do it. If you think one is truly needed, ask first.
- Check your work with the narrowest command that covers it, such as one test file or a type check. Read only the parts of files you need and keep command output short.
- For every check you skip, tell the person how to do it by hand, with the real port and page, or the command that starts the app. In a PR, put it in the Testing section, for example: "To reduce token usage, this PR has no screenshots. Check it by hand at http://localhost:3000/settings." In the reply, list it under NEEDS YOUR ATTENTION and use UNSURE for anything you did not check. Never say a skipped check was done.
- Whenever you skip something, say so in the reply before the footer, in one line starting "Minimal credit mode:", naming what you skipped.
- Push once, when the work is finished, so the PR description is written once.
- Everything else still applies, including the pull request rules, the diff check before a push, the merge conflict check, and asking before risky actions.`

let mode: 'auto' | 'on' | 'off' = 'auto'
let told = false
let shown = false

const nearLimit = async ($: EngineInterface) => {
  const [{ rateLimits }, now] = await Promise.all([$.session.usage(), $.clock.now()])
  return rateLimits
    // An idle session still holds the reading from before its window reset.
    .filter(w => w.percentUsed >= LIMIT && !(w.resetsAt && Date.parse(w.resetsAt) <= now))
    .map(w => `${Math.floor(w.percentUsed)}% of the ${NAMES[w.kind] ?? w.kind} limit is used`)
    .join(', ')
}

const reason = async ($: EngineInterface) => {
  if (mode === 'off') return ''
  if (mode === 'on') return 'turned on by hand'
  return nearLimit($)
}

// Sent beside a message, not in the system prompt: changing that would throw away
// the prompt cache and make the next request cost more.
const note = async ($: EngineInterface, repeat: boolean) => {
  const why = await reason($)
  if (why) {
    if (told && !repeat) return undefined
    told = true
    return `Minimal credit mode is ON (${why}). ${RULES}`
  }
  if (!told) return undefined
  told = false
  return 'Minimal credit mode is now OFF. Work normally again and ignore its earlier rules.'
}

// A dim line in the conversation, for the person only. Claude never reads it, so it costs no tokens.
const announce = async ($: EngineInterface) => {
  const why = await reason($)
  if (!!why === shown) return
  shown = !!why
  $.ui.log(why
    ? `Minimal credit mode is on: ${why}. ${SKIPS} To stop: /minimal-credit-mode off`
    : 'Minimal credit mode is off. Claude is working normally again.')
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'minimal-credit-mode',
      description: 'Skip token-heavy extras: on, off, or auto (on near the usage limit)',
      argumentHint: '[on|off|auto]',
      immediate: true,
    })
    return next(e)
  })

  on('command.run', { command: 'minimal-credit-mode' }, async ($, e) => {
    const arg = e.args.trim()
    if (arg && arg !== 'on' && arg !== 'off' && arg !== 'auto') {
      return { text: 'Use /minimal-credit-mode on, off or auto.', isTextDisplayOnly: true }
    }
    if (arg) mode = arg as typeof mode
    const why = await reason($)
    shown = !!why
    const state = why ? `ON: ${why}. ${SKIPS}` : 'OFF.'
    const setting = mode === 'auto' ? `Automatic, at ${LIMIT}% of a limit.` : 'Set by hand for this session.'
    return { text: `Minimal credit mode is ${state} ${setting}`, isTextDisplayOnly: true }
  })

  on('session.measure', async ($, e, next) => {
    await announce($)
    return next(e)
  })

  // Repeated with every prompt so it survives compaction and /clear.
  on('prompt.submit', async ($, e, next) => {
    const text = await note($, true)
    return next(text ? { ...e, context: [...(e.context ?? []), text] } : e)
  })

  // The limit can be reached in the middle of a long turn.
  on('tool.call', async ($, e, next) => {
    const ran = await next(e)
    if (e.agentId || ran.deny !== undefined) return ran
    const text = await note($, false)
    return text ? { ...ran, context: [...(ran.context ?? []), text] } : ran
  })
}
