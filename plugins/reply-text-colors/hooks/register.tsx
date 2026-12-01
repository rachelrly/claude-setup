import type { Register, RenderChildren } from 'claude-code'

const ATTENTION = /^NEEDS YOUR ATTENTION\b/
const COLORS: [RegExp, string][] = [
  [/^DONE:/, '#a6f4c5'],
  [/^FAILED:/, '#ff6b80'],
  [/^UNSURE:/, '#ffef85'],
  [/^PR:/, '#4782c8'],
  [/^BRANCH:/, '#b1b9f9'],
  [/^FEATURE:/, '#af87ff'],
  [/^QUESTION:/, '#f5b5ea'],
  [/^ANSWER:/, '#ff5fe0'],
  [ATTENTION, '#ffc107'],
  // Used by /triage.
  [/^PROJECT:/, '#5fd7ff'],
  [/^INFO:/, '#9e9e9e'],
  [/^RUNNING:/, '#ff9f43'],
]

const colorOf = (line: string) => COLORS.find(([re]) => re.test(line.trim()))?.[1]
const LABEL = /^[A-Z]+:\s*/
const ACTION_ITEM = /^\d+\.\s/

// Only stores images for pull requests, so it is never a branch the session worked on.
const HIDDEN_BRANCH = 'pr-screenshots'
const hideBranch = (line: string) => {
  if (!/^\s*BRANCH:/.test(line) || !line.includes(HIDDEN_BRANCH)) return line
  const names = line.trim().replace(LABEL, '').split(',').map(n => n.trim()).filter(n => n !== HIDDEN_BRANCH)
  return names.length ? `BRANCH: ${names.join(', ')}` : ''
}

export const register: Register = on => {
  on('ui.render', { component: 'AssistantMessage' }, async ($, e, next) => {
    if (e.props.isSummary) return next(e)

    const lines = e.props.text.split('\n').map(hideBranch)
    const first = lines.findIndex(l => colorOf(l))
    if (first === -1) return next({ ...e, props: { ...e.props, text: lines.join('\n') } })

    // A /triage dashboard shows its lines without labels, with a gap only before each project and each item.
    // Only the project, the feature and the state at the start of a status line are colored there.
    const triage = lines.some(l => /^PROJECT:/.test(l.trim()))
    const { Box, Text, Markdown } = $.ui.resolve(e)
    const parts: RenderChildren[] = []

    const head = lines.slice(0, first).join('\n')
    // Hand the opening text back to the engine so the reply keeps its bullet.
    if (head.trim()) parts.push(await next({ ...e, props: { ...e.props, text: head } }))

    let chunk: string[] = []
    const flush = () => {
      const text = chunk.join('\n')
      if (text.trim()) parts.push(<Markdown key={`md${parts.length}`} text={text} />)
      chunk = []
    }
    let attention = false
    for (const line of lines.slice(first)) {
      const color = colorOf(line)
      if (!color) {
        // A tight markdown list draws with no gaps, so each action item is drawn on its own.
        if (attention && ACTION_ITEM.test(line)) {
          flush()
          parts.push(<Text key={`sp${parts.length}`}> </Text>)
        }
        chunk.push(line)
        continue
      }
      flush()
      attention = ATTENTION.test(line.trim())
      // Markdown drops blank lines between blocks, so space each colored line ourselves.
      const gap = triage ? /^(PROJECT|FEATURE):/.test(line.trim()) : !/^(FEATURE|ANSWER):/.test(line.trim())
      if (parts.length && gap) parts.push(<Text key={`sp${parts.length}`}> </Text>)
      if (triage && /^(INFO|BRANCH|PR):/.test(line.trim())) {
        parts.push(<Text key={`hl${parts.length}`}>{line.trim().replace(LABEL, '')}</Text>)
        continue
      }
      if (triage && /^(DONE|UNSURE|FAILED|RUNNING):/.test(line.trim())) {
        const [state, ...rest] = line.trim().replace(LABEL, '').split(', ')
        parts.push(
          <Text key={`hl${parts.length}`}>
            <Text color={color} weight="bold">
              {state}
            </Text>
            {rest.length ? `, ${rest.join(', ')}` : ''}
          </Text>,
        )
        continue
      }
      parts.push(
        <Text key={`hl${parts.length}`} color={color} weight="bold">
          {triage ? line.trim().replace(LABEL, '') : line.trim()}
        </Text>,
      )
    }
    flush()

    return <Box flexDirection="column">{parts}</Box>
  })

}
