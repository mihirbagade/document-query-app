import { useState } from 'react'

function Highlighted({ segments }) {
  return segments.map((segment, index) =>
    segment.match ? <mark key={index}>{segment.text}</mark> : segment.text,
  )
}

const length = (segments) => segments.reduce((total, { text }) => total + text.length, 0)

export default function ResultItem({ result }) {
  const [open, setOpen] = useState(false)
  const hasMore = length(result.context) > length(result.answer)

  return (
    <li className="result">
      <p className="result-source">
        {result.filename}
        {result.page && `, page ${result.page}`}
      </p>
      <p className={open ? 'result-context' : 'result-answer'}>
        <Highlighted segments={open ? result.context : result.answer} />
      </p>
      {hasMore && (
        <button
          type="button"
          className="text-button"
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          {open ? 'Show less' : 'Show surrounding text'}
        </button>
      )}
    </li>
  )
}
