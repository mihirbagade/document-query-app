/** Fired when the server rejects the session, so the app can show the sign-in screen. */
export const SIGNED_OUT_EVENT = 'document-query:signed-out'

// Sessions are an HttpOnly cookie the browser sends by itself, so no token is kept here.
// Remove the token older versions stored in the page.
localStorage.removeItem('document-query.token')

// Failed sign-ins are answered with an error, not treated as an expired session.
const isSessionCheck = (path) => !path.startsWith('/auth/')

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`/api${path}`, options)
  } catch (error) {
    if (error.name === 'AbortError') throw error
    const offline = new Error('Could not reach the server. Check your connection.')
    offline.offline = true
    throw offline
  }

  if (response.status === 204) return null

  const body = await response.json().catch(() => null)
  if (!response.ok) {
    const { code, message, details } = body?.error ?? {}
    if (response.status === 401 && isSessionCheck(path)) {
      window.dispatchEvent(new CustomEvent(SIGNED_OUT_EVENT, { detail: message }))
    }
    const error = new Error(details?.[0]?.message ?? message ?? 'The server is not responding.')
    error.code = code
    throw error
  }
  return body
}

const sendJson = (method, path, data, signal) =>
  request(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
    signal,
  })

const postJson = (path, data, signal) => sendJson('POST', path, data, signal)

export const register = (name, email, password) =>
  postJson('/auth/register', { name, email, password })

export const login = (email, password) => postJson('/auth/login', { email, password })

export const getCurrentUser = () => request('/auth/me')

export const logout = () => request('/auth/logout', { method: 'POST' })

export const listDocuments = () => request('/documents')

export const deleteDocument = (id) => request(`/documents/${id}`, { method: 'DELETE' })

export function uploadDocument(file) {
  const body = new FormData()
  body.append('file', file)
  return request('/documents', { method: 'POST', body })
}

export const queryDocuments = ({ question, documentIds }, signal) =>
  postJson('/query', { question, document_ids: documentIds }, signal)

export const askDocuments = ({ question, documentIds }, signal) =>
  postJson('/ask', { question, document_ids: documentIds }, signal)

export const listConversations = () => request('/conversations')

export const getConversation = (id) => request(`/conversations/${id}`)

export const deleteConversation = (id) => request(`/conversations/${id}`, { method: 'DELETE' })

/**
 * Send a chat message and call `onEvent(name, data)` for each server-sent event.
 * Errors before the stream starts (sign-in, unknown conversation) are thrown like any request.
 */
export async function streamChat(body, { signal, onEvent }) {
  let response
  try {
    response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal,
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('Could not reach the server. Check your connection.')
  }

  if (!response.ok) {
    const failure = await response.json().catch(() => null)
    if (response.status === 401) {
      window.dispatchEvent(new CustomEvent(SIGNED_OUT_EVENT, { detail: failure?.error?.message }))
    }
    const error = new Error(failure?.error?.message ?? 'The server is not responding.')
    error.code = failure?.error?.code
    throw error
  }

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += value
    let end
    while ((end = buffer.indexOf('\n\n')) !== -1) {
      const block = buffer.slice(0, end)
      buffer = buffer.slice(end + 2)
      const name = block.match(/^event: (.*)$/m)?.[1]
      const data = block.match(/^data: (.*)$/m)?.[1]
      if (name && data) onEvent(name, JSON.parse(data))
    }
  }
}

export const getProfile = () => request('/profile')

export const saveProfile = (profile) => sendJson('PUT', '/profile', profile)

export const decideApproval = (id, decision) =>
  request(`/approvals/${id}/${decision}`, { method: 'POST' })

export const listPlans = () => request('/plans')

export const deletePlan = (id) => request(`/plans/${id}`, { method: 'DELETE' })

export const listTasks = () => request('/tasks')

export const createTask = (task) => postJson('/tasks', task)

export const updateTask = (id, changes) => sendJson('PATCH', `/tasks/${id}`, changes)

export const deleteTask = (id) => request(`/tasks/${id}`, { method: 'DELETE' })

export const listActivity = (limit = 50) => request(`/activity?limit=${limit}`)

export const getUsage = () => request('/usage')
