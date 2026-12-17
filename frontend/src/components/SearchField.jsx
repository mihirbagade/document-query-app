import { useEffect, useRef } from 'react'

const isTyping = (element) => element.matches('input:not([type=checkbox]), textarea')

export default function SearchField({ value, loading, onChange }) {
  const input = useRef(null)

  // "/" jumps to the search field from anywhere on the page.
  useEffect(() => {
    function handleKeyDown(event) {
      if (event.key !== '/' || event.ctrlKey || event.metaKey || isTyping(event.target)) return
      event.preventDefault()
      input.current.focus()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [])

  function clear() {
    onChange('')
    input.current.focus()
  }

  return (
    <div className="search">
      <label htmlFor="question">What do you want to find?</label>
      <div className="search-field">
        <svg className="search-icon" viewBox="0 0 20 20" aria-hidden="true">
          <circle cx="8.5" cy="8.5" r="5.5" />
          <path d="m13 13 4 4" />
        </svg>
        <input
          ref={input}
          id="question"
          type="text"
          inputMode="search"
          value={value}
          maxLength={300}
          autoComplete="off"
          placeholder="How long do refunds take?"
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={(event) => event.key === 'Escape' && clear()}
        />
        {value ? (
          <button type="button" className="text-button" onClick={clear}>
            Clear
          </button>
        ) : (
          <kbd title="Press / to search">/</kbd>
        )}
        {loading && <span className="search-progress" />}
      </div>
    </div>
  )
}
