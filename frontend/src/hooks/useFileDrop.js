import { useEffect, useState } from 'react'

const hasFiles = (event) => event.dataTransfer?.types.includes('Files')

/** Lets files be dropped anywhere in the window. Returns true while one is being dragged. */
export function useFileDrop(onDrop) {
  const [dragging, setDragging] = useState(false)

  useEffect(() => {
    function handleDragOver(event) {
      if (!hasFiles(event)) return
      event.preventDefault()
      setDragging(true)
    }
    function handleDragLeave(event) {
      // relatedTarget is only empty when the pointer leaves the window.
      if (!event.relatedTarget) setDragging(false)
    }
    function handleDrop(event) {
      if (!hasFiles(event)) return
      event.preventDefault()
      setDragging(false)
      onDrop([...event.dataTransfer.files])
    }

    window.addEventListener('dragover', handleDragOver)
    window.addEventListener('dragleave', handleDragLeave)
    window.addEventListener('drop', handleDrop)
    return () => {
      window.removeEventListener('dragover', handleDragOver)
      window.removeEventListener('dragleave', handleDragLeave)
      window.removeEventListener('drop', handleDrop)
    }
  }, [onDrop])

  return dragging
}
