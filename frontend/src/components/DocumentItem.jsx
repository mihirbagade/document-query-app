import { useState } from 'react'
import { formatAge, formatSize } from '../format.js'
import FileIcon from './FileIcon.jsx'

function describe(doc) {
  if (doc.status === 'processing') return 'Reading…'
  if (doc.status === 'failed') return doc.error
  return `${formatSize(doc.size_bytes)}, ${formatAge(doc.created_at)}`
}

export default function DocumentItem({ doc, selected, onToggle, onDelete }) {
  const [confirming, setConfirming] = useState(false)
  const ready = doc.status === 'ready'
  const active = ready && selected

  return (
    <div className={`document is-${doc.status}${active ? ' is-active' : ''}`}>
      <label>
        <FileIcon filename={doc.filename} status={doc.status} />
        <span className="document-text">
          <span className="document-name" title={doc.filename}>
            {doc.filename}
          </span>
          <span className="document-status">{describe(doc)}</span>
        </span>
        {ready && !confirming && (
          <input
            type="checkbox"
            role="switch"
            className="switch"
            aria-label={`Search in ${doc.filename}`}
            checked={selected}
            onChange={() => onToggle(doc.id)}
          />
        )}
      </label>

      {confirming ? (
        <div
          className="document-confirm"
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
