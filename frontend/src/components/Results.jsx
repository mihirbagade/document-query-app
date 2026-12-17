import ResultItem from './ResultItem.jsx'

export default function Results({ query, question, loaded, readyCount, searchedCount }) {
  const { status, data, error } = query

  if (!loaded) return null
  if (readyCount === 0) {
    return <p className="message">Upload a document to start searching.</p>
  }
  if (searchedCount === 0) {
    return <p className="message">Tick at least one document to search in.</p>
  }
  if (status === 'error') {
    return (
      <p className="message" role="alert">
        {error}
      </p>
    )
  }
  if (!data) {
    if (status === 'loading') return <p className="message">Searching…</p>
    return (
      <p className="message">
        Type a question or a few keywords. The closest passages show up as you type.
      </p>
    )
  }
  if (data.results.length === 0) {
    return (
      <p className="message" role="status">
        {data.terms.length === 0
          ? 'Add a more specific word to search for.'
          : `Nothing matches “${question.trim()}”. Try different words.`}
      </p>
    )
  }

  const count = data.results.length
  return (
    <div className={status === 'loading' ? 'results results-stale' : 'results'}>
      <p className="visually-hidden" role="status">
        {count} {count === 1 ? 'passage' : 'passages'} found
      </p>
      <ol>
        {data.results.map((result) => (
          <ResultItem key={result.passage_id} result={result} />
        ))}
      </ol>
    </div>
  )
}
