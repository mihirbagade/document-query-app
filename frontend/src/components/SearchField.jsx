import { motion } from 'motion/react'
import { useEffect, useRef, useState } from 'react'
import { useTypedExamples } from '../hooks/useTypedExamples.js'

const HEADING = 'What do you want to find?'
const EXAMPLES = [
  'How long do refunds take?',
  'When does the contract end?',
  'Who approves expenses?',
  'What is the notice period?',
]

const isTyping = (element) => element.matches('input:not([type=checkbox]), textarea')

export default function SearchField({ value, loading, onChange }) {
  const input = useRef(null)
  const [focused, setFocused] = useState(false)
  const example = useTypedExamples(EXAMPLES, focused || value !== '')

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

  function handleInputKey(event) {
    if (event.key === 'Escape') clear()
    // Results are already showing, so Enter only needs to put a phone keyboard away.
    if (event.key === 'Enter') input.current.blur()
  }

  return (
    <>
      <label className="search-label" htmlFor="question">
        {HEADING.split(' ').map((word, index) => (
          <span key={word} className="reveal">
            <motion.span
              initial={{ y: '110%' }}
              animate={{ y: 0 }}
              transition={{ duration: 0.6, delay: 0.1 + index * 0.06, ease: [0.2, 0.8, 0.2, 1] }}
            >
              {word}
            </motion.span>{' '}
          </span>
        ))}
      </label>
      <div className="search-bar">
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
            enterKeyHint="search"
            value={value}
            maxLength={300}
            autoComplete="off"
            placeholder={example}
            onFocus={() => setFocused(true)}
            onBlur={() => setFocused(false)}
            onChange={(event) => onChange(event.target.value)}
            onKeyDown={handleInputKey}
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
    </>
  )
}
