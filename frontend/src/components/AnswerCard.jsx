import { AnimatePresence, motion } from 'motion/react'
import AnswerBody from './AnswerBody.jsx'

function Loading() {
  return (
    <div className="answer-loading" role="status">
      <span className="answer-lines" aria-hidden="true">
        <span />
        <span />
        <span />
      </span>
      Reading your documents…
    </div>
  )
}

export default function AnswerCard({ answer, onRetry }) {
  const { status, data, error } = answer

  return (
    <AnimatePresence initial={false}>
      {status !== 'idle' && (
        <motion.section
          className={data && !data.grounded ? 'answer is-ungrounded' : 'answer'}
          aria-label="AI answer"
          aria-busy={status === 'loading'}
          initial={{ opacity: 0, y: -8, height: 0 }}
          animate={{ opacity: 1, y: 0, height: 'auto' }}
          exit={{ opacity: 0, y: -8, height: 0 }}
        >
          <div className="answer-inner">
            <p className="answer-label">
              <svg viewBox="0 0 20 20" aria-hidden="true">
                <path d="M10 2.5 11.6 7l4.4 1.5-4.4 1.6L10 14.5l-1.6-4.4L4 8.5 8.4 7 10 2.5Z" />
              </svg>
              AI answer from your documents
            </p>

            {status === 'loading' && <Loading />}
            {status === 'done' && <AnswerBody parts={data.answer} sources={data.sources} />}
            {status === 'error' && (
              <div className="answer-error" role="alert">
                <p>{error.message}</p>
                {error.code !== 'ai_unavailable' && (
                  <button type="button" className="text-button" onClick={onRetry}>
                    Try again
                  </button>
                )}
              </div>
            )}

            {status === 'done' && data.grounded && (
              <p className="answer-note">
                Written by AI from the passages cited. Check the sources before relying on it.
              </p>
            )}
          </div>
        </motion.section>
      )}
    </AnimatePresence>
  )
}
