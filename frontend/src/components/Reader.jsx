import { motion } from 'motion/react'
import { useEffect, useRef } from 'react'
import { toLines, toText } from '../segments.js'
import CopyButton from './CopyButton.jsx'
import Highlighted from './Highlighted.jsx'

/** Shows the selected passage beside the results on wide screens. */
export default function Reader({ result }) {
  const text = useRef(null)

  // Long passages scroll, so bring the first match into view.
  useEffect(() => {
    const mark = text.current.querySelector('mark')
    text.current.scrollTop = mark ? mark.offsetTop - text.current.clientHeight / 3 : 0
  }, [result.passage_id])

  return (
    <section className="reader" aria-label="Full passage">
      <header className="reader-header">
        <div>
          <h2>{result.filename}</h2>
          {result.page && <p>Page {result.page}</p>}
        </div>
        <CopyButton key={result.passage_id} text={toText(result.context)} />
      </header>
      <div ref={text} className="reader-text" tabIndex={0}>
        {toLines(result.context).map((line, index) => (
          <motion.p
            key={`${result.passage_id}-${index}`}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay: Math.min(index, 10) * 0.04 }}
          >
            <Highlighted segments={line} />
          </motion.p>
        ))}
      </div>
    </section>
  )
}
