import { useEffect, useState } from 'react'
import { copyText } from '../clipboard.js'

const LABELS = { idle: 'Copy', copied: 'Copied', failed: 'Copy failed' }

export default function CopyButton({ text }) {
  const [state, setState] = useState('idle')

  useEffect(() => {
    if (state === 'idle') return
    const timer = setTimeout(() => setState('idle'), 1500)
    return () => clearTimeout(timer)
  }, [state])

  async function copy() {
    try {
      await copyText(text)
      setState('copied')
    } catch {
      setState('failed')
    }
  }

  return (
    <button type="button" className="text-button" onClick={copy}>
      {LABELS[state]}
    </button>
  )
}
