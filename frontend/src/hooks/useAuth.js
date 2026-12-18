import { useCallback, useEffect, useState } from 'react'
import * as api from '../api.js'

/** Who is signed in. `user` is undefined while the session is being checked. */
export function useAuth() {
  const [user, setUser] = useState(undefined)
  const [notice, setNotice] = useState(null)

  useEffect(() => {
    if (user !== undefined) return
    api
      .getCurrentUser()
      .then(setUser)
      .catch((error) => {
        // Offline is not the same as signed out: keep the session and let the app say so.
        setUser(error.offline ? { name: '', email: '' } : null)
      })
  }, [user])

  useEffect(() => {
    function handleSignedOut(event) {
      setNotice(event.detail ?? 'Your session has ended. Sign in again.')
      setUser(null)
    }
    window.addEventListener(api.SIGNED_OUT_EVENT, handleSignedOut)
    return () => window.removeEventListener(api.SIGNED_OUT_EVENT, handleSignedOut)
  }, [])

  const signIn = useCallback(async ({ mode, name, email, password }) => {
    const session =
      mode === 'register'
        ? await api.register(name, email, password)
        : await api.login(email, password)
    setNotice(null)
    setUser(session.user)
  }, [])

  const signOut = useCallback(async () => {
    // Ends the session on the server too, which clears the cookie.
    await api.logout().catch(() => {})
    setNotice(null)
    setUser(null)
  }, [])

  return { user, notice, signIn, signOut }
}
