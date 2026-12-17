import { useState } from 'react'

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

function describe(doc) {
  if (doc.status === 'processing') return 'Reading…'
  if (doc.status === 'failed') return doc.error
  return `${doc.filename.split('.').pop().toUpperCase()}, ${formatSize(doc.size_bytes)}`
}

export default function DocumentItem({ doc, selected, onToggle, onDelete }) {
  const [confirming, setConfirming] = useState(false)
  const ready = doc.status === 'ready'

  return (
    <div className={`document is-${doc.status}`}>
      <label>
        <input
          type="checkbox"
          checked={ready && selected}
          disabled={!ready}
          onChange={() => onToggle(doc.id)}
        />
        <span className="document-text">
          <span className="document-name" title={doc.filename}>
            {doc.filename}
          </span>
          <span className="document-status">{describe(doc)}</span>
        </span>
      </label>

      {confirming ? (
        <div
          className="document-actions"
          onKeyDown={(event) => event.key === 'Escape' && setConfirming(false)}
        >
          <button
            type="button"
            className="text-button is-danger"
            aria-label={`Confirm deleting ${doc.filename}`}
            onClick={() => {
              setConfirming(false)
              onDelete(doc.id)
            }}
          >
            Delete
          </button>
          <button
            type="button"
            className="text-button"
            autoFocus
            onClick={() => setConfirming(false)}
          >
            Keep
          </button>
        </div>
      ) : (
        <button
          type="button"
          className="icon-button"
          aria-label={`Delete ${doc.filename}`}
          title="Delete"
          onClick={() => setConfirming(true)}
        >
          <svg viewBox="0 0 20 20" aria-hidden="true">
            <path d="M3.5 5.5h13M8 5.5v-2h4v2M5 5.5l.8 11h8.4l.8-11M8.4 8.5v5M11.6 8.5v5" />
          </svg>
        </button>
      )}
    </div>
  )
}
