import type { Register } from 'claude-code'

export const register: Register = on => {
  // The model reads every recent session before it writes anything, so say what the wait is for.
  let running = false

  on('command.run', { command: 'triage:triage' }, ($, e, next) => {
    running = true
    return next(e)
  })

  on('turn.complete', ($, e, next) => {
    running = false
    return next(e)
  })

  on('ui.render', { component: 'Spinner' }, ($, e, next) => {
    if (!running) return next(e)
    const message = e.props.mode === 'responding' ? 'Triage: writing the dashboard' : 'Triage: ranking what needs action in each project'
    return next({ ...e, props: { ...e.props, message } })
  })
}
