import { motion } from 'motion/react'
import { formatAge, formatDue } from '../format.js'

const ROUTES = {
  documents: 'Your documents',
  research: 'Web research',
  plan: 'Plan',
  general: 'General',
  clarify: 'Follow-up question',
}

const tokens = (count) => {
  if (count >= 1_000_000) return `${(count / 1_000_000).toFixed(count % 1_000_000 ? 1 : 0)}M`
  return count >= 1000 ? `${(count / 1000).toFixed(1)}k` : String(count)
}

function Tile({ label, value, note, tone }) {
  return (
    <div className={tone ? `tile is-${tone}` : 'tile'}>
      <span className="tile-value">{value}</span>
      <span className="tile-label">{label}</span>
      {note && <span className="tile-note">{note}</span>}
    </div>
  )
}

function NextUp({ tasks, onChange }) {
  const next = tasks
    .filter((task) => task.status !== 'done')
    // Dated tasks first, soonest first, then the rest in plan order.
    .sort((a, b) => (a.due_date ?? '9999').localeCompare(b.due_date ?? '9999'))
    .slice(0, 6)

  if (next.length === 0) return <p className="dash-empty">Nothing waiting. Nice work.</p>
  return (
    <ol className="tasks">
      {next.map((task) => {
        const due = task.due_date ? formatDue(task.due_date) : null
        return (
          <li key={task.id} className="task">
            <label>
              <input
                type="checkbox"
                className="check"
                checked={false}
                onChange={() => onChange(task.id, { status: 'done' })}
              />
              <span className="task-text">
                <span className="task-title">{task.title}</span>
              </span>
            </label>
            {due && (
              <span className={due.overdue ? 'due is-overdue' : due.soon ? 'due is-soon' : 'due'}>
                {due.overdue ? 'Overdue, ' : 'Due '}
                {due.label}
              </span>
            )}
          </li>
        )
      })}
    </ol>
  )
}

function Run({ run }) {
  const searches = run.tool_calls.filter((call) => call.tool === 'web_search').length
  const lookups = run.tool_calls.filter((call) => call.tool === 'document_search').length
  const used = [
    lookups && `${lookups} document search${lookups > 1 ? 'es' : ''}`,
    searches && `${searches} web search${searches > 1 ? 'es' : ''}`,
  ].filter(Boolean)

  return (
    <li className="run">
      <div className="run-main">
        <span className="run-title">{run.conversation_title}</span>
        <span className="run-meta">
          {formatAge(run.created_at)}
          {used.length > 0 && ` · ${used.join(', ')}`}
          {run.duration_ms != null && ` · ${(run.duration_ms / 1000).toFixed(1)}s`}
        </span>
      </div>
      <span className="run-route">{ROUTES[run.route] ?? 'Starting'}</span>
      <span className={`run-status is-${run.status}`}>{run.status}</span>
      <span className="run-tokens" title="Input and output tokens">
        {tokens(run.input_tokens)} in · {tokens(run.output_tokens)} out
      </span>
    </li>
  )
}

export default function Dashboard({ plans, activity, documents, onOpen }) {
  const openTasks = plans.tasks.filter((task) => task.status !== 'done')
  const overdue = openTasks.filter((task) => task.due_date && formatDue(task.due_date).overdue)
  const ready = (documents ?? []).filter((doc) => doc.status === 'ready').length
  const runs = activity.runs ?? []
  const spent = runs.reduce(
    (sum, run) => ({
      input: sum.input + run.input_tokens,
      output: sum.output + run.output_tokens,
      searches: sum.searches + run.tool_calls.filter((c) => c.tool === 'web_search').length,
    }),
    { input: 0, output: 0, searches: 0 },
  )

  return (
    <div className="dashboard">
      <div className="tiles">
        <Tile label="Open tasks" value={openTasks.length} />
        <Tile label="Overdue" value={overdue.length} tone={overdue.length ? 'warn' : undefined} />
        <Tile label="Plans" value={plans.plans?.length ?? 0} />
        <Tile label="Documents ready" value={ready} />
      </div>

      <section className="dash-card" aria-label="Next up">
        <header>
          <h3>Next up</h3>
          <button type="button" className="text-button" onClick={() => onOpen('plans')}>
            All plans
          </button>
        </header>
        <NextUp tasks={plans.tasks} onChange={plans.changeTask} />
      </section>

      <section className="dash-card" aria-label="Plan progress">
        <header>
          <h3>Plan progress</h3>
        </header>
        {plans.plans?.length ? (
          <ul className="dash-plans">
            {plans.plans.map((plan) => {
              const tasks = plans.tasks.filter((task) => task.plan_id === plan.id)
              const done = tasks.filter((task) => task.status === 'done').length
              const percent = tasks.length ? Math.round((done / tasks.length) * 100) : 0
              return (
                <li key={plan.id}>
                  <button type="button" onClick={() => onOpen('plans')}>
                    <span className="dash-plan-title">{plan.title}</span>
                    <span className="progress-text">
                      {done} of {tasks.length}
                    </span>
                    <span className="progress-bar" aria-hidden="true">
                      <motion.span animate={{ width: `${percent}%` }} />
                    </span>
                  </button>
                </li>
              )
            })}
          </ul>
        ) : (
          <p className="dash-empty">
            No plans yet.{' '}
            <button type="button" className="text-button" onClick={() => onOpen('assistant')}>
              Ask the assistant for one
            </button>
          </p>
        )}
      </section>

      <section className="dash-card is-wide" aria-label="Assistant activity">
        <header>
          <h3>Assistant activity</h3>
          {activity.usage && (
            <span className="dash-note" title="Resets at midnight UTC">
              Today: {activity.usage.requests} of {activity.usage.request_limit} requests,{' '}
              {tokens(activity.usage.tokens)} of {tokens(activity.usage.token_limit)} tokens,{' '}
              {activity.usage.web_searches} of {activity.usage.web_search_limit} searches
            </span>
          )}
          {runs.length > 0 && (
            <span className="dash-note">
              Last {runs.length} runs: {tokens(spent.input)} tokens in, {tokens(spent.output)} out
              {spent.searches > 0 && `, ${spent.searches} web searches`}
            </span>
          )}
        </header>
        {activity.error && (
          <p className="chat-error" role="alert">
            {activity.error}
          </p>
        )}
        {runs.length === 0 && !activity.error ? (
          <p className="dash-empty">
            {activity.runs === null ? 'Loading…' : 'No assistant activity yet.'}
          </p>
        ) : (
          <ol className="runs">
            {runs.slice(0, 10).map((run) => (
              <Run key={run.id} run={run} />
            ))}
          </ol>
        )}
      </section>
    </div>
  )
}
