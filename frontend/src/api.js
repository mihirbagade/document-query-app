async function request(path, options) {
  let response
  try {
    response = await fetch(`/api${path}`, options)
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('Could not reach the server. Check your connection.')
  }

  if (response.status === 204) return null

  const body = await response.json().catch(() => null)
  if (!response.ok) {
    const { message, details } = body?.error ?? {}
    throw new Error(details?.[0]?.message ?? message ?? 'The server is not responding.')
  }
  return body
}

export const listDocuments = () => request('/documents')

export const deleteDocument = (id) => request(`/documents/${id}`, { method: 'DELETE' })

export function uploadDocument(file) {
  const body = new FormData()
  body.append('file', file)
  return request('/documents', { method: 'POST', body })
}

export function queryDocuments({ question, documentIds }, signal) {
  return request('/query', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, document_ids: documentIds }),
    signal,
  })
}
