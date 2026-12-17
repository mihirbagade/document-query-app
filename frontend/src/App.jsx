import { useMemo, useState } from 'react'
import DocumentList from './components/DocumentList.jsx'
import Results from './components/Results.jsx'
import UploadArea from './components/UploadArea.jsx'
import { useDocuments } from './hooks/useDocuments.js'
import { useQuery } from './hooks/useQuery.js'

export default function App() {
  const { documents, errors, upload, remove, refresh } = useDocuments()
  const [question, setQuestion] = useState('')
  // Tracking what is switched off means new uploads are searched by default.
  const [excluded, setExcluded] = useState(() => new Set())

  const readyIds = useMemo(
    () => (documents ?? []).filter((doc) => doc.status === 'ready').map((doc) => doc.id),
    [documents],
  )
  const searchedIds = useMemo(
    () => readyIds.filter((id) => !excluded.has(id)),
    [readyIds, excluded],
  )
  const query = useQuery(question, searchedIds)

  function toggle(id) {
    setExcluded((current) => {
      const next = new Set(current)
      if (!next.delete(id)) next.add(id)
      return next
    })
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <h1>Document Query</h1>
        <UploadArea onUpload={upload} />
        {errors.length > 0 && (
          <div className="notice" role="alert">
            {errors.map((message) => (
              <p key={message}>{message}</p>
            ))}
            {documents === null && (
              <button type="button" className="text-button" onClick={refresh}>
                Try again
              </button>
            )}
          </div>
        )}
        <DocumentList
          documents={documents ?? []}
          excluded={excluded}
          onToggle={toggle}
          onDelete={remove}
        />
      </aside>

      <main className="main">
        <label className="question-label" htmlFor="question">
          What do you want to find?
        </label>
        <input
          id="question"
          className="question"
          type="search"
          value={question}
          maxLength={300}
          autoComplete="off"
          placeholder="How long do refunds take?"
          onChange={(event) => setQuestion(event.target.value)}
        />
        <Results
          query={query}
          question={question}
          loaded={documents !== null}
          readyCount={readyIds.length}
          searchedCount={searchedIds.length}
        />
      </main>
    </div>
  )
}
