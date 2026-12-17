import { motion, useMotionValue, useReducedMotion, useSpring, useTransform } from 'motion/react'
import { useEffect } from 'react'

const LINES = [150, 168, 132, 160, 144, 168, 120, 152, 92]
const lineY = (index) => 72 + index * 20

const SPRING = { stiffness: 90, damping: 18 }

/** Pointer position across the window, from -0.5 to 0.5, smoothed. */
function usePointer() {
  const reduced = useReducedMotion()
  const x = useSpring(useMotionValue(0), SPRING)
  const y = useSpring(useMotionValue(0), SPRING)

  useEffect(() => {
    if (reduced) return
    function handleMove(event) {
      if (event.pointerType !== 'mouse') return
      x.set(event.clientX / window.innerWidth - 0.5)
      y.set(event.clientY / window.innerHeight - 0.5)
    }
    window.addEventListener('pointermove', handleMove)
    return () => window.removeEventListener('pointermove', handleMove)
  }, [reduced, x, y])

  return { x, y }
}

/**
 * What the app does, as a loop: a page is scanned, matches light up, and the best one
 * lifts out into an answer card. The timing lives in index.css under "Scene".
 */
export default function Scene() {
  const { x, y } = usePointer()
  const rotateY = useTransform(x, [-0.5, 0.5], [-12, 12])
  const rotateX = useTransform(y, [-0.5, 0.5], [10, -10])
  const backX = useTransform(x, [-0.5, 0.5], [8, -8])
  const cardX = useTransform(x, [-0.5, 0.5], [-12, 12])
  const cardY = useTransform(y, [-0.5, 0.5], [-8, 8])

  return (
    <motion.div
      className="scene"
      style={{ rotateX, rotateY, transformPerspective: 1000 }}
      aria-hidden="true"
    >
      <svg viewBox="0 0 380 310">
        <motion.g style={{ x: backX }}>
          <rect className="scene-sheet is-far" x="34" y="18" width="216" height="268" rx="12" />
          <rect className="scene-sheet is-near" x="28" y="18" width="216" height="268" rx="12" />
        </motion.g>

        <rect className="scene-sheet" x="22" y="18" width="216" height="268" rx="12" />
        <rect className="scene-title" x="46" y="40" width="84" height="10" rx="5" />
        {LINES.map((width, index) => (
          <rect
            key={index}
            className="scene-line"
            x="46"
            y={lineY(index)}
            width={width}
            height="6"
            rx="3"
          />
        ))}
        <rect className="scene-match is-first" x="92" y={lineY(1) - 5} width="64" height="16" rx="4" />
        <rect className="scene-match is-best" x="46" y={lineY(3) - 5} width="98" height="16" rx="4" />
        <rect className="scene-match is-last" x="118" y={lineY(6) - 5} width="48" height="16" rx="4" />

        <g className="scene-beam">
          <rect x="23" y="20" width="214" height="34" fill="url(#beam)" />
          <rect x="23" y="53" width="214" height="1.5" fill="#f2c14e" />
        </g>
        <defs>
          <linearGradient id="beam" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#f2c14e" stopOpacity="0" />
            <stop offset="1" stopColor="#f2c14e" stopOpacity="0.22" />
          </linearGradient>
        </defs>

        <motion.g style={{ x: cardX, y: cardY }}>
          <g className="scene-card">
            <rect className="scene-card-body" x="186" y="182" width="180" height="96" rx="12" />
            <rect className="scene-title" x="204" y="200" width="56" height="6" rx="3" />
            <rect className="scene-line is-bright" x="310" y="223" width="34" height="6" rx="3" />
            <rect className="scene-line is-bright" x="204" y="248" width="118" height="6" rx="3" />
          </g>
          <rect className="scene-answer" x="204" y="218" width="98" height="16" rx="4" />
        </motion.g>
      </svg>
    </motion.div>
  )
}
