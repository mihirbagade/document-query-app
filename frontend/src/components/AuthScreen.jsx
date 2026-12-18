import { AnimatePresence, motion } from 'motion/react'
import { useState } from 'react'
import Footer from './Footer.jsx'
import Logo from './Logo.jsx'
import Scene from './Scene.jsx'

const COPY = {
  login: {
    title: 'Welcome back',
    lead: 'Sign in to search and ask questions about your documents.',
    submit: 'Sign in',
    busy: 'Signing in…',
    switchText: 'New here?',
    switchAction: 'Create an account',
  },
  register: {
    title: 'Create your account',
    lead: 'Your documents stay private to your account.',
    submit: 'Create account',
    busy: 'Creating account…',
    switchText: 'Already have an account?',
    switchAction: 'Sign in',
  },
}

export default function AuthScreen({ notice, onSubmit }) {
  const [mode, setMode] = useState('login')
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const copy = COPY[mode]

  async function handleSubmit(event) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setSubmitting(true)
    setError(null)
    try {
      await onSubmit({
        mode,
        name: form.get('name'),
        email: form.get('email'),
        password: form.get('password'),
      })
    } catch (failure) {
      setError(failure.message)
      setSubmitting(false)
    }
  }

  function switchMode() {
    setMode(mode === 'login' ? 'register' : 'login')
    setError(null)
  }

  return (
    <div className="auth">
      <div className="auth-showcase" aria-hidden="true">
        <Scene />
      </div>

      <div className="auth-panel">
        <h1 className="brand">
          <Logo />
          Document Query
        </h1>

        <AnimatePresence mode="wait" initial={false}>
          <motion.form
            key={mode}
            className="auth-form"
            onSubmit={handleSubmit}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -12 }}
          >
            <h2>{copy.title}</h2>
            <p className="auth-lead">{copy.lead}</p>

            {(error || notice) && (
              <p className="auth-error" role="alert">
                {error ?? notice}
              </p>
            )}

            {mode === 'register' && (
              <label className="field">
                <span>Name</span>
                <input name="name" autoComplete="name" required maxLength={100} />
              </label>
            )}
            <label className="field">
              <span>Email</span>
              <input name="email" type="email" autoComplete="email" required maxLength={255} />
            </label>
            <label className="field">
              <span>Password</span>
              <input
                name="password"
                type="password"
                autoComplete={mode === 'register' ? 'new-password' : 'current-password'}
                required
                minLength={mode === 'register' ? 8 : 1}
                maxLength={128}
              />
              {mode === 'register' && <small>At least 8 characters.</small>}
            </label>

            <button type="submit" className="button" disabled={submitting}>
              {submitting ? copy.busy : copy.submit}
            </button>

            <p className="auth-switch">
              {copy.switchText}{' '}
              <button type="button" className="text-button" onClick={switchMode}>
                {copy.switchAction}
              </button>
            </p>
          </motion.form>
        </AnimatePresence>

        <Footer />
      </div>
    </div>
  )
}
