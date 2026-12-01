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
