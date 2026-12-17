import { useEffect, useState } from 'react'
import { queryDocuments } from '../api.js'

const DEBOUNCE = 250
const MIN_LENGTH = 2

const IDLE = { status: 'idle', data: null, error: null }

/** Runs the query as the user types, and again when the searched documents change. */
export function useQuery(question, documentIds) {
  const [state, setState] = useState(IDLE)
  const trimmed = question.trim()
  const scope = documentIds.join(',')

  useEffect(() => {
    if (trimmed.length < MIN_LENGTH || !scope) {
      setState(IDLE)
      return
    }

    const controller = new AbortController()
    // Keep the previous results on screen until the new ones arrive.
    setState((current) => ({ ...current, status: 'loading' }))

    const timer = setTimeout(async () => {
      try {
        const data = await queryDocuments(
          { question: trimmed, documentIds: scope.split(',').map(Number) },
          controller.signal,
        )
        if (!controller.signal.aborted) setState({ status: 'done', data, error: null })
      } catch (error) {
        if (!controller.signal.aborted) {
          setState({ status: 'error', data: null, error: error.message })
        }
      }
    }, DEBOUNCE)

    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [trimmed, scope])

  return state
}
