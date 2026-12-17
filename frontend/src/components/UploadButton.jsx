import { useRef } from 'react'

const ACCEPT = '.pdf,.docx,.txt,.md'

export default function UploadButton({ uploading, onFiles }) {
  const input = useRef(null)

  function handleChange(event) {
    // Copy first: clearing the input empties the live FileList.
    const files = [...event.target.files]
    event.target.value = ''
    onFiles(files)
  }

  return (
    <div>
      <button
        type="button"
        className="button"
        disabled={uploading}
        onClick={() => input.current.click()}
      >
        <svg className={uploading ? 'upload-icon is-moving' : 'upload-icon'} viewBox="0 0 20 20">
          <path d="M10 13V4M6 7.5 10 3.5l4 4M3.5 13v2.5h13V13" />
        </svg>
        {uploading ? 'Uploading…' : 'Upload documents'}
      </button>
      <p className="hint">Or drop files anywhere. PDF, Word, text or Markdown, up to 10 MB.</p>
      <input ref={input} type="file" accept={ACCEPT} multiple hidden onChange={handleChange} />
    </div>
  )
}
