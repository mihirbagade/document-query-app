import { AnimatePresence, motion } from 'motion/react'
import { useState } from 'react'
import DocumentItem from './DocumentItem.jsx'

export default function DocumentList({
  documents,
  excluded,
  selectedCount,
  onToggle,
  onToggleAll,
  onDelete,
}) {
  // Small screens fold the list away. Until it is tapped, it opens when a file needs attention.
  const [opened, setOpened] = useState(null)

  if (documents.length === 0) return null

  const readyCount = documents.filter((doc) => doc.status === 'ready').length
  const allSelected = selectedCount === readyCount
  const open = opened ?? readyCount < documents.length

  return (
    <section className={open ? 'library is-open' : 'library'} aria-label="Documents">
      <button
        type="button"
        className="library-toggle"
        aria-expanded={open}
        onClick={() => setOpened(!open)}
      >
        <span>
          Searching {selectedCount} of {documents.length}{' '}
          {documents.length === 1 ? 'document' : 'documents'}
        </span>
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="m5 7.5 5 5 5-5" />
        </svg>
      </button>
      <div className="library-header">
        <h2>
          Documents <span>{documents.length}</span>
        </h2>
        {readyCount > 1 && (
          <button type="button" className="text-button" onClick={() => onToggleAll(!allSelected)}>
            {allSelected ? 'Turn all off' : 'Turn all on'}
          </button>
        )}
      </div>
      <ul className="documents">
        <AnimatePresence initial={false}>
          {documents.map((doc) => (
            <motion.li
              key={doc.id}
              className="document-row"
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
            >
              <DocumentItem
                doc={doc}
                selected={!excluded.has(doc.id)}
                onToggle={onToggle}
                onDelete={onDelete}
              />
            </motion.li>
          ))}
        </AnimatePresence>
      </ul>
    </section>
  )
}
