import { useCallback, useEffect, useRef, useState } from 'react'
import * as api from '../api.js'

/** Conversations with the assistant, and the one on screen. */
export function useChat() {
  const [conversations, setConversations] = useState(null)
  const [activeId, setActiveId] = useState(null)
  const [messages, setMessages] = useState([])
  // While the agent works: the steps it has started, in order.
  const [run, setRun] = useState(null)
  const [error, setError] = useState(null)
  const controller = useRef(null)

  const refreshList = useCallback(async () => {
    try {
      setConversations(await api.listConversations())
    } catch (failure) {
      setError(failure.message)
    }
  }, [])

  useEffect(() => {
    refreshList()
    return () => controller.current?.abort()
  }, [refreshList])

  const open = useCallback(async (id) => {
    controller.current?.abort()
    setRun(null)
    setError(null)
    setActiveId(id)
    if (id === null) {
      setMessages([])
      return
    }
    try {
      const conversation = await api.getConversation(id)
      setMessages(conversation.messages)
    } catch (failure) {
      setError(failure.message)
    }
  }, [])

  const send = useCallback(
    async (text, documentIds) => {
      const current = new AbortController()
      controller.current = current
      setError(null)
      setRun({ steps: [] })
      try {
        await api.streamChat(
          { message: text, conversation_id: activeId, document_ids: documentIds },
          {
            signal: current.signal,
            onEvent(name, data) {
              if (name === 'conversation') setActiveId(data.id)
              if (name === 'user_message') setMessages((list) => [...list, data])
              if (name === 'step') setRun((state) => ({ steps: [...state.steps, data] }))
              if (name === 'message') setMessages((list) => [...list, data])
              if (name === 'error') setError(data.message)
            },
          },
        )
      } catch (failure) {
        if (failure.name !== 'AbortError') setError(failure.message)
      } finally {
        if (controller.current === current) {
          setRun(null)
          refreshList()
        }
      }
    },
    [activeId, refreshList],
  )

  const stop = useCallback(() => controller.current?.abort(), [])

  /** Approve or dismiss a plan the assistant proposed. Returns true if it went through. */
  const decide = useCallback(async (approvalId, decision) => {
    try {
      const approval = await api.decideApproval(approvalId, decision)
      setMessages((list) =>
        list.map((message) =>
          message.approval?.id === approvalId ? { ...message, approval } : message,
        ),
      )
      return true
    } catch (failure) {
      setError(failure.message)
      return false
    }
  }, [])

  const remove = useCallback(
    async (id) => {
      try {
        await api.deleteConversation(id)
        if (id === activeId) open(null)
        refreshList()
      } catch (failure) {
        setError(failure.message)
      }
    },
    [activeId, open, refreshList],
  )

  return { conversations, activeId, messages, run, error, open, send, stop, remove, decide }
}
