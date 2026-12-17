import { AnimatePresence, motion } from 'motion/react'
import { useEffect, useState } from 'react'

function Highlighted({ segments }) {
  return segments.map((segment, index) =>
    segment.match ? <mark key={index}>{segment.text}</mark> : segment.text,
  )
}

const toText = (segments) => segments.map((segment) => segment.text).join('')

function CopyButton({ text }) {
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    if (!copied) return
    const timer = setTimeout(() => setCopied(false), 1500)
    return () => clearTimeout(timer)
  }, [copied])

  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
    } catch {
      // The browser refused clipboard access; the text can still be selected by hand.
    }
  }

  return (
    <button type="button" className="text-button" onClick={copy}>
      {copied ? 'Copied' : 'Copy'}
    </button>
  )
}

export default function ResultItem({ result, index }) {
  const [open, setOpen] = useState(false)
  const answer = toText(result.answer)
  const hasMore = toText(result.context).length > answer.length

  return (
    <motion.li
      layout="position"
      className="result"
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: Math.min(index, 6) * 0.05 }}
    >
      <p className="result-source">
        {result.filename}
        {result.page && `, page ${result.page}`}
      </p>
      <p className="result-answer">
        <Highlighted segments={result.answer} />
      </p>

      <AnimatePresence initial={false}>
        {open && (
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
        {hasMore && (
          <button
            type="button"
            className="text-button"
            aria-expanded={open}
            onClick={() => setOpen(!open)}
          >
            {open ? 'Hide full passage' : 'Show full passage'}
          </button>
        )}
        <CopyButton text={answer} />
      </div>
    </motion.li>
  )
}
