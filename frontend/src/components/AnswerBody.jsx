import { useId, useState } from 'react'

function Citation({ number, active, onSelect }) {
  return (
    <button
      type="button"
      className={active ? 'citation is-active' : 'citation'}
      aria-label={`Source ${number}`}
      onClick={() => onSelect(number)}
    >
      {number}
    </button>
  )
}

// The server only returns http and https links; this is a second check before rendering one.
function safeUrl(url) {
  try {
    const parsed = new URL(url)
    return ['https:', 'http:'].includes(parsed.protocol) ? parsed : null
  } catch {
    return null
  }
}

function SourceTitle({ source }) {
  if (source.kind === 'web') {
    const url = safeUrl(source.url)
    return (
      <span className="source-title">
        {source.title}
        {url && <span className="source-site">{url.hostname.replace(/^www\./, '')}</span>}
      </span>
    )
  }
  return (
    <span className="source-title">
      {source.filename}
      {source.page && `, page ${source.page}`}
    </span>
  )
}

/** An answer with numbered citations, and the passages or pages they point to. */
export default function AnswerBody({ parts, sources, searches = [] }) {
  const [selected, setSelected] = useState(null)
  const id = useId()

  function select(number) {
    setSelected(number === selected ? null : number)
    document
      .getElementById(`${id}-source-${number}`)
      ?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
  }

  return (
    <>
      <p className="answer-text">
        {parts.map((part, index) => (
          <span key={index}>
            {part.text}
            {part.sources.map((number) => (
              <Citation
                key={number}
                number={number}
                active={selected === number}
                onSelect={select}
              />
            ))}
          </span>
        ))}
      </p>

      {searches.length > 0 && (
        <p className="answer-searches">
          <svg viewBox="0 0 20 20" aria-hidden="true">
            <circle cx="10" cy="10" r="7.5" />
            <path d="M2.5 10h15M10 2.5c2.2 2.2 2.2 12.8 0 15M10 2.5c-2.2 2.2-2.2 12.8 0 15" />
          </svg>
          Searched the web for{' '}
          {searches.map((query, index) => (
            <span key={index} className="search-query">
              {query}
            </span>
          ))}
        </p>
      )}

      {sources.length > 0 && (
        <ol className="answer-sources" aria-label="Sources">
          {sources.map((source) => (
            <li
              key={source.number}
              id={`${id}-source-${source.number}`}
              className={selected === source.number ? 'is-active' : undefined}
            >
              <button type="button" onClick={() => select(source.number)}>
                <span className="source-number">{source.number}</span>
                <span className="source-body">
                  <SourceTitle source={source} />
                  {source.text && <span className="source-text">{source.text}</span>}
                </span>
              </button>
              {source.kind === 'web' && safeUrl(source.url) && (
                <a
                  className="source-link"
                  href={safeUrl(source.url).href}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={`Open ${source.title} in a new tab`}
                >
                  Open
                  <svg viewBox="0 0 12 12" aria-hidden="true">
                    <path d="M3 9 9 3M4 3h5v5" />
                  </svg>
                </a>
              )}
            </li>
          ))}
        </ol>
      )}
    </>
  )
}
