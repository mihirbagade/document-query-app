import { AnimatePresence, motion } from 'motion/react'
import { useEffect, useRef, useState } from 'react'
import AnswerBody from './AnswerBody.jsx'
import ProposalCard from './ProposalCard.jsx'

const SUGGESTIONS = [
  'Summarise the key points of my documents',
  'Make me a 6-week plan to learn React and build a portfolio project',
  'What skills should I learn next for a full stack role?',
  'Which certifications are worth it for a junior cloud engineer?',
  'What does my document say about notice periods?',
]

function Steps({ steps }) {
  return (
    <ol className="run-steps" aria-live="polite">
      {steps.map((step, index) => (
        <motion.li
          key={step.step}
          className={index === steps.length - 1 ? 'is-current' : 'is-done'}
          initial={{ opacity: 0, x: -8 }}
          animate={{ opacity: 1, x: 0 }}
        >
          <span className="run-step-mark" aria-hidden="true" />
          {step.label}
        </motion.li>
      ))}
      {steps.length === 0 && <li className="is-current">Starting…</li>}
    </ol>
  )
}

function ChatMessage({ message, onDecide, onOpenPlans }) {
  if (message.role === 'user') {
    return (
      <motion.li
        className="chat-message is-user"
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <p>{message.content}</p>
      </motion.li>
    )
  }
  return (
    <motion.li
      className="chat-message is-assistant"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
    >
      {message.answer ? (
        <AnswerBody
          parts={message.answer.parts}
          sources={message.answer.sources}
          searches={message.answer.searches}
        />
      ) : (
        <p className="answer-text">{message.content}</p>
      )}
      {message.approval && (
        <ProposalCard approval={message.approval} onDecide={onDecide} onOpenPlans={onOpenPlans} />
      )}
    </motion.li>
  )
}

function History({ chat, open, onPick }) {
  return (
    <aside className={open ? 'history is-open' : 'history'} aria-label="Conversations">
      <button type="button" className="button new-chat" onClick={() => onPick(null)}>
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="M10 4v12M4 10h12" />
        </svg>
        New conversation
      </button>
      {chat.conversations?.length === 0 && <p className="history-empty">No conversations yet.</p>}
      <ul>
        {chat.conversations?.map((conversation) => (
          <li
            key={conversation.id}
            className={conversation.id === chat.activeId ? 'is-active' : undefined}
          >
            <button type="button" className="history-item" onClick={() => onPick(conversation.id)}>
              {conversation.title}
            </button>
            <button
              type="button"
              className="icon-button"
              aria-label={`Delete conversation ${conversation.title}`}
              title="Delete"
              onClick={() => chat.remove(conversation.id)}
            >
              <svg viewBox="0 0 20 20" aria-hidden="true">
                <path d="M3.5 5.5h13M8 5.5v-2h4v2M5 5.5l.8 11h8.4l.8-11" />
              </svg>
            </button>
          </li>
        ))}
      </ul>
    </aside>
  )
}

export default function Assistant({
  chat,
  documentIds,
  onOpenProfile,
  onOpenPlans,
  onPlansChanged,
}) {
  const [draft, setDraft] = useState('')
  const [historyOpen, setHistoryOpen] = useState(false)
  const end = useRef(null)
  const field = useRef(null)
  const running = chat.run !== null

  useEffect(() => {
    end.current?.scrollIntoView({ block: 'end', behavior: 'smooth' })
  }, [chat.messages.length, chat.run?.steps.length, chat.error])

  // Grow the box with its text, up to a limit set in CSS.
  useEffect(() => {
    const box = field.current
    box.style.height = 'auto'
    box.style.height = `${box.scrollHeight}px`
  }, [draft])

  function send(text) {
    const message = text.trim()
    if (!message || running) return
    setDraft('')
    chat.send(message, documentIds)
  }

  async function decide(approvalId, decision) {
    const done = await chat.decide(approvalId, decision)
    if (done && decision === 'approve') onPlansChanged()
    return done
  }

  function pick(id) {
    setHistoryOpen(false)
    chat.open(id)
    field.current.focus()
  }

  const title = chat.conversations?.find((c) => c.id === chat.activeId)?.title

  return (
    <div className="assistant">
      <History chat={chat} open={historyOpen} onPick={pick} />

      <section className="thread" aria-label="Conversation">
        <header className="thread-header">
          <button
            type="button"
            className="text-button history-toggle"
            aria-expanded={historyOpen}
            onClick={() => setHistoryOpen(!historyOpen)}
          >
            {historyOpen ? 'Hide conversations' : 'Conversations'}
          </button>
          <h2>{title ?? 'New conversation'}</h2>
          {chat.activeId !== null && (
            <button type="button" className="text-button thread-new" onClick={() => pick(null)}>
              New
            </button>
          )}
        </header>

        {chat.messages.length === 0 && !running ? (
          <div className="thread-empty">
            <h3>Ask the assistant</h3>
            <p>
              It answers from your documents when they are relevant, with sources, and helps with
              studies and careers otherwise, and can draft a plan for you to approve.{' '}
              <button type="button" className="text-button" onClick={onOpenProfile}>
                Add your goals
              </button>{' '}
              for advice that fits you.
            </p>
            <div className="suggestions">
              {SUGGESTIONS.map((suggestion) => (
                <button key={suggestion} type="button" onClick={() => send(suggestion)}>
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <ol className="chat-messages">
            {chat.messages.map((message) => (
              <ChatMessage
                key={message.id}
                message={message}
                onDecide={decide}
                onOpenPlans={onOpenPlans}
              />
            ))}
            <AnimatePresence>
              {running && (
                <motion.li
                  className="chat-message is-assistant is-running"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                >
                  <Steps steps={chat.run.steps} />
                </motion.li>
              )}
            </AnimatePresence>
          </ol>
        )}

        {chat.error && (
          <p className="chat-error" role="alert">
            {chat.error}
          </p>
        )}
        <div ref={end} />

        <form
          className="composer"
          onSubmit={(event) => {
            event.preventDefault()
            send(draft)
          }}
        >
          <textarea
            ref={field}
            rows={1}
            value={draft}
            maxLength={2000}
            placeholder="Message the assistant"
            aria-label="Message"
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault()
                send(draft)
              }
            }}
          />
          {running ? (
            <button type="button" className="ask-button" onClick={chat.stop}>
              Stop
            </button>
          ) : (
            <button type="submit" className="ask-button" disabled={!draft.trim()}>
              Send
            </button>
          )}
        </form>
      </section>
    </div>
  )
}
