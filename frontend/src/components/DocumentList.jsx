function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

function describe(doc) {
  if (doc.status === 'processing') return 'Reading…'
  if (doc.status === 'failed') return doc.error
  return formatSize(doc.size_bytes)
}

export default function DocumentList({ documents, excluded, onToggle, onDelete }) {
  if (documents.length === 0) return null

  function confirmDelete(doc) {
    if (window.confirm(`Delete ${doc.filename}?`)) onDelete(doc.id)
  }

  return (
    <section aria-labelledby="documents-heading">
      <h2 id="documents-heading">Search in</h2>
      <ul className="documents">
        {documents.map((doc) => (
          <li key={doc.id} className={`document document-${doc.status}`}>
            <label>
              <input
                type="checkbox"
                checked={doc.status === 'ready' && !excluded.has(doc.id)}
                disabled={doc.status !== 'ready'}
                onChange={() => onToggle(doc.id)}
              />
              <span className="document-text">
                <span className="document-name" title={doc.filename}>
                  {doc.filename}
                </span>
                <span className="document-status">{describe(doc)}</span>
              </span>
            </label>
            <button
              type="button"
              className="text-button"
              aria-label={`Delete ${doc.filename}`}
              onClick={() => confirmDelete(doc)}
            >
              Delete
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
