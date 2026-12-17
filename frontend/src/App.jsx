import { AnimatePresence, MotionConfig, motion } from 'motion/react'
import { useCallback, useMemo, useState } from 'react'
import DocumentList from './components/DocumentList.jsx'
import DropZone from './components/DropZone.jsx'
import Footer from './components/Footer.jsx'
import Logo from './components/Logo.jsx'
import Results from './components/Results.jsx'
import SearchField from './components/SearchField.jsx'
import { useDocuments } from './hooks/useDocuments.js'
import { useFileDrop } from './hooks/useFileDrop.js'
import { useQuery } from './hooks/useQuery.js'

export default function App() {
  const { documents, offline, uploading, errors, upload, remove, refresh, dismissErrors } =
    useDocuments()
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
  const busy =
    uploading ||
    query.status === 'loading' ||
    (documents ?? []).some((doc) => doc.status === 'processing')

  const handleFiles = useCallback(
    (files) => {
      if (files.length > 0 && !uploading) upload(files)
    },
    [upload, uploading],
  )
  const dragging = useFileDrop(handleFiles)

  function toggle(id) {
    setExcluded((current) => {
      const next = new Set(current)
      if (!next.delete(id)) next.add(id)
      return next
    })
  }

  return (
    <MotionConfig reducedMotion="user" transition={{ duration: 0.25, ease: [0.2, 0.8, 0.2, 1] }}>
      <div className="layout">
        <aside className="sidebar">
          <h1 className="brand">
            <Logo busy={busy} />
            Document Query
          </h1>

          <AnimatePresence initial={false}>
            {errors.length > 0 && (
              <motion.div
                className="notice"
                role="alert"
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                exit={{ opacity: 0, height: 0 }}
              >
                {errors.map((message, index) => (
                  <p key={index}>{message}</p>
                ))}
                <button type="button" className="text-button" onClick={dismissErrors}>
                  Dismiss
                </button>
              </motion.div>
            )}
          </AnimatePresence>

          <DocumentList
            documents={documents ?? []}
            excluded={excluded}
            selectedCount={searchedIds.length}
            onToggle={toggle}
            onToggleAll={(selected) => setExcluded(new Set(selected ? [] : readyIds))}
            onDelete={remove}
          />

          <DropZone uploading={uploading} onFiles={handleFiles} />
        </aside>

        <div className="content">
          <main className="main">
            <SearchField
              value={question}
              loading={query.status === 'loading'}
              onChange={setQuestion}
            />
            <Results
              query={query}
              question={question}
              loaded={documents !== null}
              offline={offline}
              hasDocuments={documents?.length > 0}
              readyCount={readyIds.length}
              searchedCount={searchedIds.length}
              onRetry={refresh}
            />
          </main>
          <Footer />
        </div>
      </div>

      <AnimatePresence>
        {dragging && (
          <motion.div
            className="drop-overlay"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.15 }}
          >
            <p>{uploading ? 'Wait for the current upload to finish' : 'Drop to upload'}</p>
          </motion.div>
        )}
      </AnimatePresence>
    </MotionConfig>
  )
}
