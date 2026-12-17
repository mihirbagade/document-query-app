import { useCallback, useEffect, useState } from 'react'
import * as api from '../api.js'

const POLL_INTERVAL = 1000

export function useDocuments() {
  const [documents, setDocuments] = useState(null)
  const [errors, setErrors] = useState([])

  const refresh = useCallback(async () => {
    try {
      setDocuments(await api.listDocuments())
      setErrors([])
    } catch (error) {
      setErrors([error.message])
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  // Keep checking while the server is still reading a file.
  useEffect(() => {
    if (!documents?.some((doc) => doc.status === 'processing')) return
    const timer = setTimeout(async () => {
      try {
        setDocuments(await api.listDocuments())
      } catch {
        // A new array re-runs this effect, so one failed check does not end the polling.
        setDocuments((current) => [...current])
      }
    }, POLL_INTERVAL)
    return () => clearTimeout(timer)
  }, [documents])

  const upload = useCallback(async (files) => {
    setErrors([])
    for (const file of files) {
      try {
        const created = await api.uploadDocument(file)
        setDocuments((current) => [created, ...(current ?? [])])
      } catch (error) {
        setErrors((current) => [...current, `${file.name}: ${error.message}`])
      }
    }
  }, [])

  const remove = useCallback(async (id) => {
    setErrors([])
    try {
      await api.deleteDocument(id)
      setDocuments((current) => current.filter((doc) => doc.id !== id))
    } catch (error) {
      setErrors([error.message])
    }
  }, [])

  return { documents, errors, upload, remove, refresh }
}
