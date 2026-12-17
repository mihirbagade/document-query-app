import { useRef } from 'react'

const ACCEPT = '.pdf,.docx,.txt,.md'

/** Fills the rest of the sidebar. On phones it shrinks to a button in the header. */
export default function DropZone({ uploading, onFiles }) {
  const input = useRef(null)

  function handleChange(event) {
    // Copy first: clearing the input empties the live FileList.
    const files = [...event.target.files]
    event.target.value = ''
    onFiles(files)
  }

  return (
    <>
      <button
        type="button"
        className={uploading ? 'dropzone is-uploading' : 'dropzone'}
        disabled={uploading}
        onClick={() => input.current.click()}
      >
        <svg className="dropzone-art" viewBox="0 0 120 84" aria-hidden="true">
          <rect className="dropzone-sheet is-left" x="40" y="14" width="40" height="54" rx="6" />
          <rect className="dropzone-sheet is-right" x="40" y="14" width="40" height="54" rx="6" />
          <g className="dropzone-front">
            <rect className="dropzone-sheet" x="40" y="12" width="40" height="54" rx="6" />
            <path className="dropzone-arrow" d="M60 49V30M52 37.5l8-8 8 8" />
          </g>
        </svg>
        <svg className="dropzone-icon" viewBox="0 0 20 20" aria-hidden="true">
          <path d="M10 13V4M6 7.5 10 3.5l4 4M3.5 13v2.5h13V13" />
        </svg>
        <span className="dropzone-title">
          {uploading ? (
            'Uploading…'
          ) : (
            <>
              Upload<span className="dropzone-extra"> documents</span>
            </>
          )}
        </span>
        <span className="dropzone-hint">
          Click to choose files, or drop them anywhere on the page
        </span>
        <span className="dropzone-hint is-formats">PDF, Word, text, Markdown. Up to 10 MB.</span>
      </button>
      <input ref={input} type="file" accept={ACCEPT} multiple hidden onChange={handleChange} />
    </>
  )
}
