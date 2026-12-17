/** A small page with the file type on it. A beam scans it while the file is being read. */
export default function FileIcon({ filename, status }) {
  const type = filename.split('.').pop().toLowerCase()

  return (
    <svg className={`file-icon is-${type} is-${status}`} viewBox="0 0 36 44" aria-hidden="true">
      <path className="file-page" d="M6 1h16.5L35 13.5V38a5 5 0 0 1-5 5H6a5 5 0 0 1-5-5V6a5 5 0 0 1 5-5Z" />
      <path className="file-fold" d="M22.5 1v8.5a4 4 0 0 0 4 4H35" />
      <text x="18" y="33" textAnchor="middle">
        {type.toUpperCase()}
      </text>
      {status === 'processing' && <path className="file-beam" d="M1 3h34" />}
    </svg>
  )
}
