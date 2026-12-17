import { AnimatePresence, motion } from 'motion/react'
import DocumentItem from './DocumentItem.jsx'

export default function DocumentList({
  documents,
  excluded,
  allSelected,
  onToggle,
  onToggleAll,
  onDelete,
}) {
  if (documents.length === 0) return null

  const readyCount = documents.filter((doc) => doc.status === 'ready').length

  return (
    <section className="library" aria-labelledby="library-heading">
      <div className="library-header">
        <h2 id="library-heading">Search in</h2>
        {readyCount > 1 && (
          <button type="button" className="text-button" onClick={() => onToggleAll(!allSelected)}>
            {allSelected ? 'Clear all' : 'Select all'}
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
