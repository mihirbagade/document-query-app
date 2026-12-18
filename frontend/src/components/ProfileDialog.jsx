import { useEffect, useRef, useState } from 'react'
import * as api from '../api.js'

const LEVELS = [
  ['', 'Not set'],
  ['student', 'Student'],
  ['graduate', 'Recent graduate'],
  ['early_career', 'Early career (1 to 3 years)'],
  ['experienced', 'Experienced (3+ years)'],
  ['career_change', 'Changing careers'],
]

const EMPTY = { goal: '', field: '', level: '', location: '', weekly_hours: '' }

/** What the assistant knows about you. Everything is optional. */
export default function ProfileDialog({ open, onClose }) {
  const dialog = useRef(null)
  const [form, setForm] = useState(EMPTY)
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState(null)

  useEffect(() => {
    const element = dialog.current
    if (!open) {
      if (element.open) element.close()
      return
    }
    if (!element.open) element.showModal()

    let current = true
    setStatus('loading')
    setError(null)
    api
      .getProfile()
      .then((profile) => {
        if (!current) return
        setForm(Object.fromEntries(Object.keys(EMPTY).map((key) => [key, profile[key] ?? ''])))
        setStatus('idle')
      })
      .catch((failure) => {
        if (!current) return
        setError(failure.message)
        setStatus('failed')
      })
    return () => {
      current = false
    }
  }, [open])

  const change = (key) => (event) =>
    setForm((current) => ({ ...current, [key]: event.target.value }))

  async function submit(event) {
    event.preventDefault()
    setStatus('saving')
    setError(null)
    try {
      await api.saveProfile({
        goal: form.goal.trim() || null,
        field: form.field.trim() || null,
        level: form.level || null,
        location: form.location.trim() || null,
        weekly_hours: form.weekly_hours === '' ? null : Number(form.weekly_hours),
      })
      onClose()
    } catch (failure) {
      setError(failure.message)
      setStatus('idle')
    }
  }

  return (
    <dialog
      ref={dialog}
      className="dialog"
      aria-labelledby="profile-title"
      onClose={onClose}
      onMouseDown={(event) => event.target === event.currentTarget && onClose()}
    >
      <form className="dialog-body" onSubmit={submit}>
        <h2 id="profile-title">Your profile</h2>
        <p className="dialog-lead">
          The assistant uses this to tailor advice and plans. It stays in your account, and you can
          leave anything blank.
        </p>

        <label className="field">
          <span>Your goal</span>
          <textarea
            rows={3}
            maxLength={500}
            value={form.goal}
            placeholder="For example: get a junior frontend developer job within a year"
            onChange={change('goal')}
          />
        </label>
        <label className="field">
          <span>Field of study or work</span>
          <input
            maxLength={100}
            value={form.field}
            placeholder="Computer science"
            onChange={change('field')}
          />
        </label>
        <div className="field-row">
          <label className="field">
            <span>Stage</span>
            <select value={form.level} onChange={change('level')}>
              {LEVELS.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Hours a week</span>
            <input
              type="number"
              min={1}
              max={80}
              inputMode="numeric"
              value={form.weekly_hours}
              placeholder="8"
              onChange={change('weekly_hours')}
            />
          </label>
        </div>
        <label className="field">
          <span>Location</span>
          <input
            maxLength={100}
            value={form.location}
            placeholder="Pune, India"
            onChange={change('location')}
          />
        </label>

        {error && (
          <p className="auth-error" role="alert">
            {error}
          </p>
        )}

        <div className="dialog-actions">
          <button type="button" className="text-button" onClick={onClose}>
            Cancel
          </button>
          <button
            type="submit"
            className="button"
            disabled={status === 'loading' || status === 'saving' || status === 'failed'}
          >
            {status === 'saving' ? 'Saving…' : 'Save profile'}
          </button>
        </div>
      </form>
    </dialog>
  )
}
