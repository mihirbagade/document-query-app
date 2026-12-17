import { motion } from 'motion/react'
import PageIllustration from './PageIllustration.jsx'
import ResultItem from './ResultItem.jsx'

function EmptyState({ title, children, illustrated = false }) {
  return (
    <motion.div
      key={title}
      className="empty"
      role="status"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
    >
      {illustrated && <PageIllustration />}
      <div>
        <h2>{title}</h2>
        {children}
      </div>
    </motion.div>
  )
}

export default function Results({
  query,
  question,
  loaded,
  offline,
  hasDocuments,
  readyCount,
  searchedCount,
  onRetry,
}) {
  const { status, data, error } = query

  if (offline) {
    return (
      <EmptyState title="Can’t reach the server">
        <p>Check that the backend and MySQL are running. This page reconnects by itself.</p>
        <button type="button" className="text-button" onClick={onRetry}>
          Try again now
        </button>
      </EmptyState>
    )
  }
  if (!loaded) return null
  if (readyCount === 0) {
    return hasDocuments ? (
      <EmptyState title="Nothing to search yet" illustrated>
        <p>You can search a document as soon as it has been read.</p>
      </EmptyState>
    ) : (
      <EmptyState title="Skip to the part you need" illustrated>
        <p>Upload a document, ask a question, and see the sentences that answer it.</p>
      </EmptyState>
    )
  }
  if (searchedCount === 0) {
    return (
      <EmptyState title="No documents selected">
        <p>Tick at least one document to search in.</p>
      </EmptyState>
    )
  }
  if (status === 'error') {
    return (
      <EmptyState title="The search didn’t work">
        <p>{error}</p>
      </EmptyState>
    )
  }
  if (!data) {
    if (status === 'loading') return null
    return (
      <EmptyState title="Ready when you are" illustrated>
        <p>Type a question or a few keywords. Matching passages appear as you type.</p>
      </EmptyState>
    )
  }
  if (data.results.length === 0) {
    return data.terms.length === 0 ? (
      <EmptyState title="Keep typing">
        <p>Add a more specific word to search for.</p>
      </EmptyState>
    ) : (
      <EmptyState title="No matches">
        <p>Nothing matches “{question.trim()}”. Try different words.</p>
      </EmptyState>
    )
  }

  const count = data.results.length
  return (
    <div className="results">
      <p className="results-count" role="status">
        {count} {count === 1 ? 'passage' : 'passages'}, best match first
      </p>
      <ol>
        {data.results.map((result, index) => (
          <ResultItem key={result.passage_id} result={result} index={index} />
        ))}
      </ol>
    </div>
  )
}
