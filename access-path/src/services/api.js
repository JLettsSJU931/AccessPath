const API_BASE = '/api'

// Centralized function for communicating with FastAPI
async function apiFetch(endpoint, options = {}) {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers
    }
  })

  // Handle unsuccessful responses
  if (!response.ok) {
    let message = `API Error: ${response.status}`

    try {
      const errorData = await response.json()
      message = errorData.detail || errorData.message || message
    } catch {
      // Keep the default error message
    }

    throw new Error(message)
  }

  // Handle responses without a body
  if (response.status === 204) {
    return null
  }

  return response.json()
}

// ------------------------------------
// BACKEND HEALTH
// ------------------------------------

export function getHealth() {
  return apiFetch('/health')
}

// ------------------------------------
// BUILDINGS AND FLOORS
// ------------------------------------

export function getBuildings() {
  return apiFetch('/buildings')
}

// ------------------------------------
// CAMPUS NODES / LOCATIONS
// ------------------------------------

export function getNodes(filters = {}) {
  const params = new URLSearchParams()

  if (filters.building) {
    params.set('building', filters.building)
  }

  if (filters.floor !== undefined && filters.floor !== null) {
    params.set('floor', filters.floor)
  }

  if (filters.type) {
    params.set('type', filters.type)
  }

  if (filters.q) {
    params.set('q', filters.q)
  }

  const query = params.toString()

  return apiFetch(`/nodes${query ? `?${query}` : ''}`)
}

export function getNode(nodeId) {
  return apiFetch(`/nodes/${encodeURIComponent(nodeId)}`)
}

// ------------------------------------
// FLOOR PLAN CONNECTIONS / EDGES
// ------------------------------------

export function getFloorEdges(building, floor) {
  return apiFetch(
    `/buildings/${encodeURIComponent(building)}/floors/${floor}/edges`
  )
}

// ------------------------------------
// ROUTE CALCULATION
// ------------------------------------

export function getRoute({
  start,
  goal,
  accessible = true,
  algorithm = 'astar',
  avoid = []
}) {
  const params = new URLSearchParams()

  params.set('start', start)
  params.set('goal', goal)
  params.set('accessible', accessible)
  params.set('algorithm', algorithm)

  // The backend accepts multiple avoid parameters
  avoid.forEach(nodeId => {
    params.append('avoid', nodeId)
  })

  return apiFetch(`/route?${params.toString()}`)
}

// ------------------------------------
// CLOSURES
// ------------------------------------

export function getClosures() {
  return apiFetch('/closures')
}

// ------------------------------------
// CLOSE AND OPEN NODES
// ------------------------------------

export function closeNode(nodeId, description = '') {
  return apiFetch(
    `/nodes/${encodeURIComponent(nodeId)}/close`,
    {
      method: 'POST',
      body: JSON.stringify({ description })
    }
  )
}

export function openNode(nodeId) {
  return apiFetch(
    `/nodes/${encodeURIComponent(nodeId)}/open`,
    {
      method: 'POST'
    }
  )
}

// ------------------------------------
// CLOSE AND OPEN EDGES
// ------------------------------------

export function closeEdge(a, b, description = '') {
  const params = new URLSearchParams({ a, b })

  if (description) {
    params.set('description', description)
  }

  return apiFetch(`/edges/close?${params.toString()}`, {
    method: 'POST'
  })
}

export function openEdge(a, b) {
  const params = new URLSearchParams({ a, b })

  return apiFetch(`/edges/open?${params.toString()}`, {
    method: 'POST'
  })
}

// ------------------------------------
// RELOAD GRAPH FROM DATABASE
// ------------------------------------

export function reloadGraph() {
  return apiFetch('/reload', {
    method: 'POST'
  })
}
// ------------------------------------
// LIVE HAZARDS
// ------------------------------------

export function getHazards(filters = {}) {
  const params = new URLSearchParams()
  if (filters.status) params.set('status', filters.status)
  if (filters.building) params.set('building', filters.building)
  if (filters.floor !== undefined && filters.floor !== null) {
    params.set('floor', filters.floor)
  }
  const query = params.toString()
  return apiFetch(`/hazards${query ? `?${query}` : ''}`)
}

export function reportHazard({
  building,
  floor,
  canvas_x,
  canvas_y,
  hazard_type,
  description = ''
}) {
  return apiFetch('/hazards', {
    method: 'POST',
    body: JSON.stringify({
      building,
      floor,
      canvas_x,
      canvas_y,
      hazard_type,
      description: description || null
    })
  })
}

export function resolveHazard(hazardId) {
  return apiFetch(`/hazards/${encodeURIComponent(hazardId)}/resolve`, {
    method: 'POST'
  })
}
