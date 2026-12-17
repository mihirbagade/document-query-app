import { AnimatePresence, motion } from 'motion/react'
import { toText } from '../segments.js'
import CopyButton from './CopyButton.jsx'
import Highlighted from './Highlighted.jsx'

/**
 * On wide screens choosing a result opens it in the reader. Otherwise the passage
 * opens underneath the answer.
 */
export default function ResultItem({ result, index, wide, open, onToggle }) {
  const answer = toText(result.answer)
  const hasMore = toText(result.context).length > answer.length

  function handleClick(event) {
    // Leave buttons and text selection alone.
    if (event.target.closest('button') || window.getSelection().toString()) return
    onToggle()
  }

  return (
    <motion.li
      layout="position"
      className="result"
      onClick={wide ? handleClick : undefined}
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: Math.min(index, 6) * 0.05 }}
    >
      {wide && open && <motion.span layoutId="selection" className="result-selection" />}
      <p className="result-source">
        {result.filename}
        {result.page && `, page ${result.page}`}
      </p>
      <p className="result-answer">
        <Highlighted segments={result.answer} />
      </p>

      <AnimatePresence initial={false}>
        {!wide && open && (
          <motion.div
            className="result-context"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
          >
            <p>
              <Highlighted segments={result.context} />
            </p>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="result-actions">
        {wide ? (
          <button type="button" className="text-button" aria-pressed={open} onClick={onToggle}>
            {open ? 'Reading' : 'Read passage'}
          </button>
        ) : (
          hasMore && (
            <button type="button" className="text-button" aria-expanded={open} onClick={onToggle}>
              {open ? 'Hide full passage' : 'Show full passage'}
            </button>
          )
        )}
        <CopyButton text={answer} />
      </div>
    </motion.li>
  )
}
