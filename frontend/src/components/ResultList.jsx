import { useState } from 'react'
import { useMediaQuery } from '../hooks/useMediaQuery.js'
import Reader from './Reader.jsx'
import ResultItem from './ResultItem.jsx'

// Keep in step with the .results.is-wide layout in index.css.
const WIDE = '(min-width: 1180px)'

export default function ResultList({ results }) {
  const wide = useMediaQuery(WIDE)
  const [selectedId, setSelectedId] = useState(null)
  const selected = results.find((result) => result.passage_id === selectedId)
  // The reader is never empty: the best match fills it until another one is picked.
  const reading = selected ?? results[0]

  function isOpen(result) {
    return result === (wide ? reading : selected)
  }

  function toggle(result) {
    setSelectedId(!wide && isOpen(result) ? null : result.passage_id)
  }

  return (
    <div className={wide ? 'results is-wide' : 'results'}>
      <div>
        <p className="results-count" role="status">
          {results.length} {results.length === 1 ? 'passage' : 'passages'}, best match first
        </p>
        <ol>
          {results.map((result, index) => (
            <ResultItem
              key={result.passage_id}
              result={result}
              index={index}
              wide={wide}
              open={isOpen(result)}
              onToggle={() => toggle(result)}
            />
          ))}
        </ol>
      </div>
      {wide && <Reader result={reading} />}
    </div>
  )
}
