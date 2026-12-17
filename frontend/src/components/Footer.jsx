import { motion } from 'motion/react'

const AUTHOR = 'Mihir Rajesh Bagade'
const PROFILE = 'https://github.com/mihirbagade'
const REPOSITORY = `${PROFILE}/document-query-app`

const EASE = [0.2, 0.8, 0.2, 1]

const stroke = {
  hidden: { pathLength: 0, opacity: 0 },
  visible: (delay) => ({
    pathLength: 1,
    opacity: 1,
    transition: {
      pathLength: { duration: 0.8, delay, ease: 'easeInOut' },
      opacity: { duration: 0.01, delay },
    },
  }),
}

const word = {
  hidden: { opacity: 0, y: 14 },
  visible: (index) => ({
    opacity: 1,
    y: 0,
    transition: { duration: 0.5, delay: 0.5 + index * 0.12, ease: EASE },
  }),
}

const marker = {
  hidden: { scaleX: 0 },
  visible: { scaleX: 1, transition: { duration: 0.7, delay: 1.1, ease: EASE } },
}

function FooterLink({ href, children }) {
  return (
    <a href={href} target="_blank" rel="noreferrer">
      {children}
      <svg viewBox="0 0 12 12" aria-hidden="true">
        <path d="M3 9 9 3M4 3h5v5" />
      </svg>
    </a>
  )
}

export default function Footer() {
  return (
    <footer className="footer">
      <motion.div
        className="signature"
        initial="hidden"
        whileInView="visible"
        viewport={{ once: true }}
      >
        <svg className="monogram" viewBox="0 0 48 48" aria-hidden="true">
          <rect x="0.75" y="0.75" width="46.5" height="46.5" rx="13" />
          <motion.path variants={stroke} custom={0.1} d="M11 33V16l6.5 9 6.5-9v17" />
          <motion.path
            variants={stroke}
            custom={0.6}
            d="M29 33V16h4.5a4 4 0 0 1 0 8H29h5.5a4.5 4.5 0 0 1 0 9H29"
          />
        </svg>
        <p>
          <span className="signature-label">Created by</span>{' '}
          <strong className="author">
            <motion.span className="author-marker" variants={marker} aria-hidden="true" />
            {AUTHOR.split(' ').map((name, index) => (
              <motion.span key={name} className="author-word" variants={word} custom={index}>
                {name}{' '}
              </motion.span>
            ))}
          </strong>
        </p>
      </motion.div>

      <div className="footer-info">
        <nav aria-label="Author links">
          <FooterLink href={PROFILE}>GitHub</FooterLink>
          <FooterLink href={REPOSITORY}>Source code</FooterLink>
        </nav>
        <p>
          © {new Date().getFullYear()} {AUTHOR}. All rights reserved.
        </p>
      </div>
    </footer>
  )
}
