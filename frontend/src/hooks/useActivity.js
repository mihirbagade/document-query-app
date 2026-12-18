import { useCallback, useEffect, useState } from 'react'
import { getUsage, listActivity } from '../api.js'

/** The assistant's recent runs. Reloads whenever `active` turns true, so it is fresh on view. */
export function useActivity(active) {
  const [runs, setRuns] = useState(null)
  const [usage, setUsage] = useState(null)
  const [error, setError] = useState(null)

  const refresh = useCallback(async () => {
    try {
      const [nextRuns, nextUsage] = await Promise.all([listActivity(), getUsage()])
      setRuns(nextRuns)
      setUsage(nextUsage)
      setError(null)
    } catch (failure) {
      setError(failure.message)
    }
  }, [])

  useEffect(() => {
    if (active) refresh()
  }, [active, refresh])

  return { runs, usage, error, refresh }
}
