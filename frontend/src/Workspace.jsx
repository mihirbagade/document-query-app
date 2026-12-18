import { AnimatePresence, motion } from 'motion/react'
import { useCallback, useMemo, useState } from 'react'
import Account from './components/Account.jsx'
import AnswerCard from './components/AnswerCard.jsx'
import Assistant from './components/Assistant.jsx'
import Dashboard from './components/Dashboard.jsx'
import Plans from './components/Plans.jsx'
import ProfileDialog from './components/ProfileDialog.jsx'
import DocumentList from './components/DocumentList.jsx'
import DropZone from './components/DropZone.jsx'
import Footer from './components/Footer.jsx'
import Logo from './components/Logo.jsx'
import Results from './components/Results.jsx'
import SearchField from './components/SearchField.jsx'
import { useActivity } from './hooks/useActivity.js'
import { useAsk } from './hooks/useAsk.js'
import { useChat } from './hooks/useChat.js'
import { useDocuments } from './hooks/useDocuments.js'
import { usePlans } from './hooks/usePlans.js'
import { useFileDrop } from './hooks/useFileDrop.js'
import { useQuery } from './hooks/useQuery.js'

export default function Workspace({ user, onSignOut }) {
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
  const answer = useAsk()
  const chat = useChat()
  const plans = usePlans()
  const [profileOpen, setProfileOpen] = useState(false)
  const [view, setView] = useState(() => localStorage.getItem('document-query.view') ?? 'search')
  const activity = useActivity(view === 'dashboard')
  const openTasks = plans.tasks.filter((task) => task.status !== 'done').length
  const busy =
    chat.run !== null ||
    uploading ||
    query.status === 'loading' ||
    answer.status === 'loading' ||
    (documents ?? []).some((doc) => doc.status === 'processing')

  const handleFiles = useCallback(
    (files) => {
      if (files.length > 0 && !uploading) upload(files)
    },
    [upload, uploading],
  )
  const dragging = useFileDrop(handleFiles)

  function changeView(next) {
    setView(next)
    localStorage.setItem('document-query.view', next)
  }

  function handleQuestionChange(value) {
    setQuestion(value)
    // An answer belongs to the question it was asked for.
    if (answer.status !== 'idle' && value.trim() !== answer.question) answer.reset()
  }

  function handleAsk() {
    const trimmed = question.trim()
    if (trimmed.length >= 3 && searchedIds.length > 0) answer.ask(trimmed, searchedIds)
  }

  function toggle(id) {
    setExcluded((current) => {
      const next = new Set(current)
      if (!next.delete(id)) next.add(id)
      return next
    })
  }

  return (
    <>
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

          <Account user={user} onSignOut={onSignOut} onOpenProfile={() => setProfileOpen(true)} />
        </aside>

        <div className="content">
          <main className="main">
            <div className="view-tabs" role="tablist" aria-label="View">
              {[
                ['dashboard', 'Dashboard'],
                ['search', 'Search'],
                ['assistant', 'Assistant'],
                ['plans', 'Plans'],
              ].map(([id, label]) => (
                <button
                  key={id}
                  type="button"
                  role="tab"
                  aria-selected={view === id}
                  onClick={() => changeView(id)}
                >
                  {view === id && <motion.span layoutId="view-tab" className="view-tab-pill" />}
                  <span>
                    {label}
                    {id === 'plans' && openTasks > 0 && (
                      <span className="tab-count">{openTasks}</span>
                    )}
                  </span>
                </button>
              ))}
            </div>

            {view === 'dashboard' ? (
              <Dashboard
                plans={plans}
                activity={activity}
                documents={documents}
                onOpen={changeView}
              />
            ) : view === 'plans' ? (
              <Plans data={plans} onOpenAssistant={() => changeView('assistant')} />
            ) : view === 'assistant' ? (
              <Assistant
                chat={chat}
                documentIds={searchedIds}
                onOpenProfile={() => setProfileOpen(true)}
                onOpenPlans={() => changeView('plans')}
                onPlansChanged={plans.refresh}
              />
            ) : (
              <>
                <SearchField
                  value={question}
                  loading={query.status === 'loading'}
                  canAsk={searchedIds.length > 0}
                  asking={answer.status === 'loading'}
                  onChange={handleQuestionChange}
                  onAsk={handleAsk}
                />
                <AnswerCard answer={answer} onRetry={handleAsk} />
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
              </>
            )}
          </main>
          <Footer />
        </div>
      </div>

      <ProfileDialog open={profileOpen} onClose={() => setProfileOpen(false)} />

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
    </>
  )
}
