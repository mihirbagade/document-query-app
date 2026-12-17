import { useCallback, useEffect, useState } from 'react'
import * as api from '../api.js'

const POLL_INTERVAL = 1000
const RETRY_INTERVAL = 4000

export function useDocuments() {
  const [documents, setDocuments] = useState(null)
  const [offline, setOffline] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [errors, setErrors] = useState([])

  const refresh = useCallback(async () => {
    try {
      setDocuments(await api.listDocuments())
      setOffline(false)
    } catch {
      setOffline(true)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  // Reconnect without a page reload once the server is back.
  useEffect(() => {
    if (!offline) return
    const timer = setInterval(refresh, RETRY_INTERVAL)
    return () => clearInterval(timer)
  }, [offline, refresh])

  // Keep checking while the server is still reading a file.
  useEffect(() => {
    if (offline || !documents?.some((doc) => doc.status === 'processing')) return
    const timer = setTimeout(refresh, POLL_INTERVAL)
    return () => clearTimeout(timer)
  }, [documents, offline, refresh])

  const upload = useCallback(async (files) => {
    setErrors([])
    setUploading(true)
    for (const file of files) {
      try {
        const created = await api.uploadDocument(file)
        setDocuments((current) => [created, ...(current ?? [])])
      } catch (error) {
        setErrors((current) => [...current, `${file.name}: ${error.message}`])
      }
    }
    setUploading(false)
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

  const dismissErrors = useCallback(() => setErrors([]), [])

  return { documents, offline, uploading, errors, upload, remove, refresh, dismissErrors }
}
