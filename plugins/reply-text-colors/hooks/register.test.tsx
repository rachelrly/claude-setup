import { expect, test } from 'claude-code/testing'

const draw = async ($: any, on: any, text: string) => {
  on('ui.render', ($: any, e: any) => {
    const { Text } = $.ui.resolve(e)
    return <Text>{e.props.text}</Text>
  })
  return $.ui.mount({
    plugin: 'reply-text-colors',
    component: 'AssistantMessage',
    requestId: 'r',
    surface: 'terminal',
    props: { text, isFirstOfReply: true },
  })
}

for (const [given, shown] of [
  ['BRANCH: add-login, pr-screenshots', 'BRANCH: add-login'],
  ['BRANCH: pr-screenshots, add-login, notes', 'BRANCH: add-login, notes'],
  ['BRANCH: pr-screenshots-page', 'BRANCH: pr-screenshots-page'],
]) {
  test(`${given} shows as ${shown}`, async ($, on) => {
    const ui = await draw($, on, `Done.\n\n${given}\n\nFEATURE: Add login`)
    expect((await ui.find({ type: 'Text', text: /^BRANCH/ }))?.text).toBe(shown)
    await ui.unmount()
  })
}

test('the BRANCH line goes when pr-screenshots is the only branch', async ($, on) => {
  const ui = await draw($, on, 'Done.\n\nBRANCH: pr-screenshots\n\nFEATURE: Add login')
  expect(await ui.find({ type: 'Text', text: /BRANCH|pr-screenshots/ })).toBe(undefined)
  expect((await ui.find({ type: 'Text', text: /^FEATURE/ }))?.text).toBe('FEATURE: Add login')
  await ui.unmount()
})

test('pr-screenshots stays hidden when the reply has no other label', async ($, on) => {
  const ui = await draw($, on, 'Done.\n\nBRANCH: pr-screenshots')
  expect((await ui.find({ type: 'Text', text: /Done/ }))?.text).not.toMatch(/pr-screenshots/)
  await ui.unmount()
})

test('the question and answer are colored, each on its own line', async ($, on) => {
  const ui = await draw($, on, 'It works.\n\nQUESTION: Does it work?\n\nANSWER: Yes. It was checked.')
  const question = await ui.find({ type: 'Text', text: /^QUESTION/ })
  const answer = await ui.find({ type: 'Text', text: /^ANSWER/ })
  expect(question?.text).toBe('QUESTION: Does it work?')
  expect(answer?.text).toBe('ANSWER: Yes. It was checked.')
  expect(question?.props.color).toBe('#f5b5ea')
  expect(answer?.props.color).toBe('#ff5fe0')
  await ui.unmount()
})

test('a blank row comes before each action item', async ($, on) => {
  const ui = await draw(
    $,
    on,
    'Done.\n\nFEATURE: Add login\n\nNEEDS YOUR ATTENTION\nThe page is ready.\n\n1. Open it. See [A] Page\n2. Pick a color.\n\n3. Merge it.',
  )
  const rows = (await ui.findAll({})).filter((row: any) => row.type !== 'Box')
  expect(rows.map((row: any) => row.text.trim())).toEqual([
    'Done.',
    'FEATURE: Add login',
    '',
    'NEEDS YOUR ATTENTION',
    'The page is ready.',
    '',
    '1. Open it. See [A] Page',
    '',
    '2. Pick a color.',
    '',
    '3. Merge it.',
  ])
  await ui.unmount()
})

test('a numbered list outside the attention block stays one list', async ($, on) => {
  const ui = await draw($, on, 'Done.\n\nFEATURE: Add login\n\n1. One\n2. Two')
  expect((await ui.find({ type: 'Markdown', text: /One/ }))?.text).toMatch(/1\. One\n2\. Two/)
  await ui.unmount()
})
