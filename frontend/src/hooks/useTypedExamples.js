import { useReducedMotion } from 'motion/react'
import { useEffect, useState } from 'react'

const TYPE_DELAY = 55
const ERASE_DELAY = 25
const HOLD = 2200

/** Types each example out, holds it, erases it and moves on. Stops while `paused`. */
export function useTypedExamples(examples, paused) {
  const still = useReducedMotion() || paused
  const [{ index, length, erasing }, setState] = useState({
    index: 0,
    length: examples[0].length,
    erasing: false,
  })
  const example = examples[index]

  useEffect(() => {
    if (still) return
    const full = !erasing && length === example.length
    const delay = full ? HOLD : erasing ? ERASE_DELAY : TYPE_DELAY

    const timer = setTimeout(() => {
      if (full) setState({ index, length, erasing: true })
      else if (erasing && length === 0) {
        setState({ index: (index + 1) % examples.length, length: 1, erasing: false })
      } else setState({ index, length: length + (erasing ? -1 : 1), erasing })
    }, delay)
    return () => clearTimeout(timer)
  }, [still, examples, example, index, length, erasing])

  return still ? example : example.slice(0, length)
}
