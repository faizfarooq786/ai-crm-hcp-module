const BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `Request failed (${res.status})`)
  }
  return res.json()
}

export const api = {
  getHcps: (search = '') => request(`/hcps?search=${encodeURIComponent(search)}`),
  getInteractions: () => request('/interactions'),
  createInteraction: (data) =>
    request('/interactions', { method: 'POST', body: JSON.stringify(data) }),
  updateInteraction: (id, data) =>
    request(`/interactions/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  getFollowUps: () => request('/followups'),
  chat: (message, sessionId) =>
    request('/chat', {
      method: 'POST',
      body: JSON.stringify({ message, session_id: sessionId }),
    }),
}
