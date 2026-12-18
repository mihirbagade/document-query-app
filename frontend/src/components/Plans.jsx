import { AnimatePresence, motion } from 'motion/react'
import { useState } from 'react'
import { formatDue } from '../format.js'

function TaskRow({ task, onChange, onRemove }) {
  const done = task.status === 'done'
  const due = task.due_date && !done ? formatDue(task.due_date) : null

  return (
    <li className={done ? 'task is-done' : 'task'}>
      <label>
        <input
          type="checkbox"
          className="check"
          checked={done}
          onChange={() => onChange(task.id, { status: done ? 'todo' : 'done' })}
        />
        <span className="task-text">
          <span className="task-title">{task.title}</span>
          {task.details && <span className="task-details">{task.details}</span>}
        </span>
      </label>
      {due && (
        <span className={due.overdue ? 'due is-overdue' : due.soon ? 'due is-soon' : 'due'}>
          {due.overdue ? 'Overdue, ' : 'Due '}
          {due.label}
        </span>
      )}
      <button
        type="button"
        className="icon-button"
        aria-label={`Delete task ${task.title}`}
        title="Delete task"
        onClick={() => onRemove(task.id)}
      >
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="M5 5l10 10M15 5 5 15" />
        </svg>
      </button>
    </li>
  )
}

function AddTask({ onAdd }) {
  const [title, setTitle] = useState('')

  function submit(event) {
    event.preventDefault()
    const text = title.trim()
    if (!text) return
    onAdd(text)
    setTitle('')
  }

  return (
    <form className="add-task" onSubmit={submit}>
      <input
        value={title}
        maxLength={200}
        placeholder="Add a task"
        aria-label="New task"
        onChange={(event) => setTitle(event.target.value)}
      />
      <button type="submit" className="text-button" disabled={!title.trim()}>
        Add
      </button>
    </form>
  )
}

function Progress({ done, total }) {
  const percent = total ? Math.round((done / total) * 100) : 0
  return (
    <div className="progress">
      <div
        className="progress-bar"
        role="progressbar"
        aria-valuenow={percent}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Progress"
      >
        <motion.span animate={{ width: `${percent}%` }} />
      </div>
      <span className="progress-text">
        {done} of {total} done
      </span>
    </div>
  )
}

function PlanCard({ plan, tasks, defaultOpen, data }) {
  const [open, setOpen] = useState(defaultOpen)
  const [confirming, setConfirming] = useState(false)
  const done = tasks.filter((task) => task.status === 'done').length

  return (
    <li className="plan">
      <header className="plan-header">
        <button
          type="button"
          className="plan-toggle"
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          <svg viewBox="0 0 20 20" aria-hidden="true">
            <path d="m7 5 5 5-5 5" />
          </svg>
          <span className="plan-title">{plan.title}</span>
        </button>
        {confirming ? (
          <span className="plan-confirm">
            <button
              type="button"
              className="text-button is-danger"
              aria-label={`Confirm deleting ${plan.title}`}
              onClick={() => data.removePlan(plan.id)}
            >
              Delete plan
            </button>
            <button
              type="button"
              className="text-button"
              autoFocus
              onClick={() => setConfirming(false)}
            >
              Keep
            </button>
          </span>
        ) : (
          <button
            type="button"
            className="text-button"
            aria-label={`Delete plan ${plan.title}`}
            onClick={() => setConfirming(true)}
          >
            Delete
          </button>
        )}
      </header>
      <Progress done={done} total={tasks.length} />

      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            className="plan-body"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
          >
            {plan.summary && <p className="plan-summary">{plan.summary}</p>}
            <ol className="tasks">
              {tasks.map((task) => (
                <TaskRow
                  key={task.id}
                  task={task}
                  onChange={data.changeTask}
                  onRemove={data.removeTask}
                />
              ))}
            </ol>
            <AddTask onAdd={(title) => data.addTask(title, plan.id)} />
          </motion.div>
        )}
      </AnimatePresence>
    </li>
  )
}

export default function Plans({ data, onOpenAssistant }) {
  const { plans, tasks, error, refresh } = data

  if (plans === null) {
    return error ? (
      <div className="plans-empty" role="alert">
        <h3>Could not load your plans</h3>
        <p>{error}</p>
        <button type="button" className="text-button" onClick={refresh}>
          Try again
        </button>
      </div>
    ) : null
  }

  const standalone = tasks.filter((task) => task.plan_id === null)

  return (
    <div className="plans">
      {error && (
        <p className="chat-error" role="alert">
          {error}
        </p>
      )}

      {plans.length === 0 && standalone.length === 0 && (
        <div className="plans-empty">
          <h3>No plans yet</h3>
          <p>
            Ask the assistant for a plan, such as a study schedule or a learning path. You review
            it, and it is only saved when you approve it.
          </p>
          <button type="button" className="button" onClick={onOpenAssistant}>
            Ask the assistant
          </button>
        </div>
      )}

      <ul className="plan-list">
        {plans.map((plan, index) => (
          <PlanCard
            key={plan.id}
            plan={plan}
            tasks={tasks.filter((task) => task.plan_id === plan.id)}
            defaultOpen={index === 0}
            data={data}
          />
        ))}
        <li className="plan other-tasks">
          <h3>Other tasks</h3>
          {standalone.length > 0 && (
            <ol className="tasks">
              {standalone.map((task) => (
                <TaskRow
                  key={task.id}
                  task={task}
                  onChange={data.changeTask}
                  onRemove={data.removeTask}
                />
              ))}
            </ol>
          )}
          <AddTask onAdd={(title) => data.addTask(title, null)} />
        </li>
      </ul>
    </div>
  )
}
