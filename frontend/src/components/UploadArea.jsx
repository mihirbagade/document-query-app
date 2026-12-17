import { useRef, useState } from 'react'

const ACCEPT = '.pdf,.docx,.txt,.md'

export default function UploadArea({ onUpload }) {
  const input = useRef(null)
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)

  async function send(fileList) {
    // Copy first: clearing the input empties the live FileList.
    const files = [...fileList]
    input.current.value = ''
    if (files.length === 0 || uploading) return
    setUploading(true)
    await onUpload(files)
    setUploading(false)
  }

  return (
    <div
      className={dragging ? 'upload upload-active' : 'upload'}
      onDragOver={(event) => {
        event.preventDefault()
        setDragging(true)
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault()
        setDragging(false)
        send(event.dataTransfer.files)
      }}
    >
      <button
        type="button"
        className="button"
        disabled={uploading}
        onClick={() => input.current.click()}
      >
        {uploading ? 'Uploading…' : 'Upload documents'}
      </button>
      <p>Or drop them here. PDF, Word, text or Markdown.</p>
      <input
        ref={input}
        type="file"
        accept={ACCEPT}
        multiple
        hidden
        onChange={(event) => send(event.target.files)}
      />
    </div>
  )
}
