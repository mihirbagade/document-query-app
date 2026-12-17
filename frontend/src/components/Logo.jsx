/** The brand mark. Its lines move while the app is uploading, reading or searching. */
export default function Logo({ busy }) {
  return (
    <svg className={busy ? 'logo is-busy' : 'logo'} viewBox="0 0 32 32" aria-hidden="true">
      <rect className="logo-tile" width="32" height="32" rx="7" />
      <path className="logo-line" d="M8 10h16" />
      <path className="logo-line is-marker" d="M8 16h13" />
      <path className="logo-line" d="M8 22h10" />
    </svg>
  )
}
