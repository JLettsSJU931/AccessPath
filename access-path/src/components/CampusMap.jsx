import { useEffect, useState } from 'react'
import { getFloorEdges } from '../services/api'

export default function CampusMap({
  building,
  floor,
  planUrl,
  nodes = [],
  route,
  closures = [],
  start,
  goal
}) {
  const [edges, setEdges] = useState([])
  const [loading, setLoading] = useState(false)
  const [mapError, setMapError] = useState('')
  const [showGraphMesh, setShowGraphMesh] = useState(false)
  const [hoveredNode, setHoveredNode] = useState(null)
  const [zoom, setZoom] = useState(1)
  const [pan, setPan] = useState({ x: 0, y: 0 })
  const [isDragging, setIsDragging] = useState(false)
  const [dragOrigin, setDragOrigin] = useState({ x: 0, y: 0 })

  useEffect(() => {
    let cancelled = false

    async function loadEdges() {
      if (!building || floor === null || floor === undefined) {
        setEdges([])
        return
      }

      setLoading(true)
      setMapError('')

      try {
        const data = await getFloorEdges(building, floor)
        if (!cancelled) {
          setEdges(data.features || [])
        }
      } catch (error) {
        if (!cancelled) {
          setEdges([])
          setMapError(error.message)
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    loadEdges()
    return () => {
      cancelled = true
    }
  }, [building, floor])

  useEffect(() => {
    setHoveredNode(null)
    setZoom(1)
    setPan({ x: 0, y: 0 })
  }, [building, floor])

  function handleFocusRoute() {
    const floorRouteNodes = (route?.found ? route.path || [] : []).filter(
      n => n.building === building && n.floor === floor
    )
    if (floorRouteNodes.length === 0) {
      setZoom(1.6)
      setPan({ x: 0, y: 0 })
      return
    }
    const xs = floorRouteNodes.map(n => Number(n.canvas_x))
    const ys = floorRouteNodes.map(n => Number(n.canvas_y))
    const minX = Math.min(...xs)
    const maxX = Math.max(...xs)
    const minY = Math.min(...ys)
    const maxY = Math.max(...ys)

    const span = Math.max(maxX - minX, maxY - minY, 160)
    const targetZoom = Math.min(Math.max(820 / (span + 140), 1.4), 3.2)
    const centerX = (minX + maxX) / 2
    const centerY = (minY + maxY) / 2

    setZoom(Number(targetZoom.toFixed(2)))
    setPan({
      x: ((500 - centerX) / 1000) * 650 * targetZoom,
      y: ((500 - centerY) / 1000) * 520 * targetZoom
    })
  }

  const floorNodes = nodes.filter(
    node => node.building === building && node.floor === floor
  )

  const routeNodes = route?.found ? route.path || [] : []
  const routeIds = new Set(routeNodes.map(node => node.id))

  const routeSegments = routeNodes
    .slice(0, -1)
    .map((node, index) => ({
      from: node,
      to: routeNodes[index + 1]
    }))
    .filter(
      ({ from, to }) =>
        from.building === building &&
        from.floor === floor &&
        to.building === building &&
        to.floor === floor
    )

  function isNodeClosed(node) {
    return (
      node.is_active === false ||
      closures.some(
        closure => closure.kind === 'node' && closure.what === node.id
      )
    )
  }

  function formatNodeType(type) {
    if (!type) return 'Location'
    return type.charAt(0).toUpperCase() + type.slice(1).replace('_', ' ')
  }

  function renderEdge(feature, index) {
    const geometry = feature.geometry
    if (!geometry) return null

    const lines =
      geometry.type === 'LineString'
        ? [geometry.coordinates]
        : geometry.type === 'MultiLineString'
        ? geometry.coordinates
        : null

    if (!lines) return null

    return lines.map((line, lineIndex) => (
      <polyline
        key={`${index}-${lineIndex}`}
        points={line.map(([x, y]) => `${x},${y}`).join(' ')}
        fill="none"
        stroke="#94a3b8"
        strokeOpacity="0.25"
        strokeWidth="1.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    ))
  }

  if (!building || floor === null || floor === undefined) {
    return (
      <div className="map-placeholder">
        Select a building and floor to view the campus map.
      </div>
    )
  }

  return (
    <div className="campus-map">
      <div className="campus-map-header">
        <div>
          <h2>{building}</h2>
          <p>Floor {floor}</p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
          {loading && (
            <span className="map-loading">
              Loading map connections...
            </span>
          )}
          <div
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.25rem',
              background: '#f8fafc',
              border: '1px solid #cbd5e1',
              borderRadius: '6px',
              padding: '0.15rem 0.3rem'
            }}
          >
            <button
              type="button"
              onClick={() => setZoom(z => Math.max(1, Number((z - 0.35).toFixed(2))))}
              title="Zoom out"
              style={{ border: 'none', background: 'transparent', color: '#0f172a', fontSize: '1rem', fontWeight: 700, cursor: 'pointer', padding: '0.2rem 0.5rem' }}
            >
              −
            </button>
            <span style={{ fontSize: '0.78rem', color: '#334155', minWidth: '3.2rem', lineHeight: 1.2, padding: '0 0.25rem', textAlign: 'center' }}>
              {Math.round(zoom * 100)}%
            </span>
            <button
              type="button"
              onClick={() => setZoom(z => Math.min(4, Number((z + 0.35).toFixed(2))))}
              title="Zoom in"
              style={{ border: 'none', background: 'transparent', color: '#0f172a', fontSize: '1rem', fontWeight: 700, cursor: 'pointer', padding: '0.2rem 0.5rem' }}
            >
              +
            </button>
            {route?.found && (
              <button
                type="button"
                onClick={handleFocusRoute}
                style={{
                  borderLeft: '1px solid #cbd5e1',
                  borderTop: 'none',
                  borderRight: 'none',
                  borderBottom: 'none',
                  background: 'transparent',
                  color: '#991b1b',
                  fontSize: '0.76rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  padding: '0.15rem 0.45rem'
                }}
              >
                Focus Route
              </button>
            )}
            {(zoom > 1 || pan.x !== 0 || pan.y !== 0) && (
              <button
                type="button"
                onClick={() => {
                  setZoom(1)
                  setPan({ x: 0, y: 0 })
                }}
                style={{
                  borderLeft: '1px solid #cbd5e1',
                  borderTop: 'none',
                  borderRight: 'none',
                  borderBottom: 'none',
                  background: 'transparent',
                  color: '#475569',
                  fontSize: '0.76rem',
                  cursor: 'pointer',
                  padding: '0.15rem 0.4rem'
                }}
              >
                Reset
              </button>
            )}
          </div>
          <label
            style={{
              fontSize: '0.82rem',
              color: '#475569',
              display: 'flex',
              alignItems: 'center',
              gap: '0.35rem',
              cursor: 'pointer'
            }}
          >
            <input
              type="checkbox"
              checked={showGraphMesh}
              onChange={e => setShowGraphMesh(e.target.checked)}
            />
            Show Graph Mesh
          </label>
        </div>
      </div>

      {mapError && (
        <div className="map-error">
          Unable to load map connections: {mapError}
        </div>
      )}

      <div
        className="map-canvas"
        onWheel={e => {
          e.preventDefault()
          const delta = e.deltaY < 0 ? 0.25 : -0.25
          setZoom(z => {
            const next = Math.min(4, Math.max(1, Number((z + delta).toFixed(2))))
            if (next === 1) setPan({ x: 0, y: 0 })
            return next
          })
        }}
        onMouseDown={e => {
          if (zoom <= 1) return
          setIsDragging(true)
          setDragOrigin({ x: e.clientX - pan.x, y: e.clientY - pan.y })
        }}
        onMouseMove={e => {
          if (!isDragging) return
          setPan({ x: e.clientX - dragOrigin.x, y: e.clientY - dragOrigin.y })
        }}
        onMouseUp={() => setIsDragging(false)}
        onMouseLeave={() => setIsDragging(false)}
        style={{
          overflow: 'hidden',
          cursor: zoom > 1 ? (isDragging ? 'grabbing' : 'grab') : 'default'
        }}
      >
        <div
          className="map-stage"
          style={{
            position: 'relative',
            width: '100%',
            height: 'auto',
            transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`,
            transformOrigin: 'center center',
            transition: isDragging ? 'none' : 'transform 140ms ease-out'
          }}
        >
        {planUrl ? (
          <img
            src={planUrl}
            alt={`${building} floor ${floor}`}
            className="floor-plan-image"
          />
        ) : (
          <div className="missing-floor-plan">
            No floor-plan image is available for this floor.
          </div>
        )}

        {planUrl && (
          <svg
            className="map-overlay"
            viewBox="0 0 1000 1000"
            preserveAspectRatio="none"
            role="img"
            aria-label={`${building} floor ${floor} navigation map`}
          >
            {showGraphMesh && (
              <g className="map-edges">
                {edges.map((feature, index) => renderEdge(feature, index))}
              </g>
            )}

            <g className="route-lines">
              {routeSegments.map(({ from, to }, index) => (
                <g key={index}>
                  <line
                    x1={from.canvas_x}
                    y1={from.canvas_y}
                    x2={to.canvas_x}
                    y2={to.canvas_y}
                    stroke="#ffffff"
                    strokeWidth="12"
                    strokeLinecap="round"
                  />
                  <line
                    x1={from.canvas_x}
                    y1={from.canvas_y}
                    x2={to.canvas_x}
                    y2={to.canvas_y}
                    stroke="#2563eb"
                    strokeWidth="7.5"
                    strokeLinecap="round"
                  />
                </g>
              ))}
            </g>

            <g className="map-nodes">
              {floorNodes.map(node => {
                const isStart = node.id === start
                const isGoal = node.id === goal
                const isOnRoute = routeIds.has(node.id)
                const isClosed = isNodeClosed(node)
                const isHovered = hoveredNode?.id === node.id
                const isWaypoint = node.type === 'hallway' || node.type === 'waypoint'
                const isStairs = node.type === 'stairs'
                const isTransition =
                  node.type === 'elevator' ||
                  node.type === 'ramp' ||
                  node.type === 'entrance' ||
                  isStairs

                if (
                  !showGraphMesh &&
                  !isStart &&
                  !isGoal &&
                  !isOnRoute &&
                  !isClosed &&
                  !isTransition
                ) {
                  return null
                }

                let fill = '#64748b'
                let opacity = 0.85
                let radius = 4.5

                if (isClosed) {
                  fill = '#dc2626'
                  opacity = 1
                  radius = 9.5
                } else if (isStart) {
                  fill = '#16a34a'
                  opacity = 1
                  radius = 10
                } else if (isGoal) {
                  fill = '#dc2626'
                  opacity = 1
                  radius = 10
                } else if (isOnRoute) {
                  fill = '#2563eb'
                  opacity = 1
                  radius = isWaypoint ? 3.5 : 6.5
                } else if (isStairs) {
                  fill = '#d97706'
                  opacity = 0.9
                  radius = 5.5
                } else if (isTransition) {
                  fill = '#4f46e5'
                  opacity = 0.9
                  radius = 6
                } else if (isWaypoint) {
                  fill = '#0d9488'
                  opacity = 0.9
                  radius = 4.5
                }

                if (isHovered) {
                  radius += 2.5
                  opacity = 1
                }

                return (
                  <g
                    key={node.id}
                    className="map-node"
                    style={{ pointerEvents: 'auto', cursor: 'pointer' }}
                    onMouseEnter={() => setHoveredNode(node)}
                    onMouseLeave={() => setHoveredNode(null)}
                  >
                    {/* Invisible larger hit target so small dots are easy to hover */}
                    <circle
                      cx={node.canvas_x}
                      cy={node.canvas_y}
                      r={Math.max(radius + 6, 10)}
                      fill="transparent"
                    />
                    {(isStart || isGoal || isClosed || isHovered) && (
                      <circle
                        cx={node.canvas_x}
                        cy={node.canvas_y}
                        r={radius + 4}
                        fill="none"
                        stroke={isHovered && !isStart && !isGoal && !isClosed ? '#0f172a' : fill}
                        strokeOpacity="0.4"
                        strokeWidth="2.5"
                      />
                    )}
                    <circle
                      cx={node.canvas_x}
                      cy={node.canvas_y}
                      r={radius}
                      fill={fill}
                      fillOpacity={opacity}
                      stroke="#ffffff"
                      strokeWidth={isWaypoint && !isOnRoute ? '0.8' : '1.8'}
                    />
                    {isClosed && (
                      <g stroke="#ffffff" strokeWidth="2.6" strokeLinecap="round">
                        <line
                          x1={node.canvas_x - 4.5}
                          y1={node.canvas_y - 4.5}
                          x2={node.canvas_x + 4.5}
                          y2={node.canvas_y + 4.5}
                        />
                        <line
                          x1={node.canvas_x + 4.5}
                          y1={node.canvas_y - 4.5}
                          x2={node.canvas_x - 4.5}
                          y2={node.canvas_y + 4.5}
                        />
                      </g>
                    )}
                  </g>
                )
              })}
            </g>
          </svg>
        )}
        </div>

        {planUrl && hoveredNode && (
          <div
            style={{
              position: 'absolute',
              left: `${Math.min(Math.max(hoveredNode.canvas_x / 10, 12), 82)}%`,
              top: `${Math.max(hoveredNode.canvas_y / 10 - 3, 6)}%`,
              transform:
                hoveredNode.canvas_y < 160
                  ? 'translate(-50%, 16px)'
                  : 'translate(-50%, -100%)',
              background: 'rgba(15, 23, 42, 0.95)',
              color: '#f8fafc',
              padding: '8px 12px',
              borderRadius: '8px',
              boxShadow: '0 8px 20px rgba(0, 0, 0, 0.25)',
              pointerEvents: 'none',
              zIndex: 30,
              minWidth: '175px',
              fontSize: '0.8rem',
              lineHeight: 1.4
            }}
          >
            <div style={{ fontWeight: 700, fontSize: '0.88rem', color: '#ffffff' }}>
              {hoveredNode.label}
            </div>
            <div style={{ color: '#cbd5e1', marginTop: '2px' }}>
              {hoveredNode.building} • Floor {hoveredNode.floor} • {formatNodeType(hoveredNode.type)}
            </div>
            <div style={{ marginTop: '4px', display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
              <span
                style={{
                  padding: '1px 6px',
                  borderRadius: '4px',
                  fontSize: '0.72rem',
                  fontWeight: 600,
                  background: hoveredNode.accessible ? '#14532d' : '#78350f',
                  color: hoveredNode.accessible ? '#86efac' : '#fde68a'
                }}
              >
                {hoveredNode.accessible ? 'ADA Accessible' : 'Non-Accessible'}
              </span>
              {isNodeClosed(hoveredNode) && (
                <span
                  style={{
                    padding: '1px 6px',
                    borderRadius: '4px',
                    fontSize: '0.72rem',
                    fontWeight: 600,
                    background: '#7f1d1d',
                    color: '#fca5a5'
                  }}
                >
                  Closed
                </span>
              )}
            </div>
          </div>
        )}

        {planUrl && (
          <>
            <div className="map-label start-label">
              <span className="map-label-dot start-dot" />
              Start
            </div>

            <div className="map-label destination-label">
              <span className="map-label-dot destination-dot" />
              Destination
            </div>
          </>
        )}
      </div>

      <div className="map-footer">
        <span>{floorNodes.length} locations</span>
        <span>{edges.length} map connections</span>
        {route?.found && <span>{routeNodes.length} route stops</span>}
      </div>
    </div>
  )
}
