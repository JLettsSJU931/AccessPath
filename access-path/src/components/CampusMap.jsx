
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
  goal,
  activeNodeId
}) {
  const [edges, setEdges] = useState([])
  const [loading, setLoading] = useState(false)
  const [mapError, setMapError] = useState('')

  // Load connections for the selected building and floor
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
    const img = document.querySelector('.floor-plan-image')

    if (img) {
      console.log('Floor plan dimensions:', {
        naturalWidth: img.naturalWidth,
        naturalHeight: img.naturalHeight,
        aspectRatio: img.naturalWidth / img.naturalHeight
      })
    }
  }, [planUrl])
  // Only display nodes belonging to the selected floor
  const floorNodes = nodes.filter(node =>
    node.building === building &&
    node.floor === floor
  )
  console.table(
    floorNodes
      .filter(node => node.type !== 'room')
      .map(node => ({
        id: node.id,
        label: node.label,
        type: node.type,
        x: node.canvas_x,
        y: node.canvas_y
    }))
)
  // Determine which nodes are part of the calculated route
  const routeNodes = route?.found ? route.path || [] : []

  const routeIds = new Set(routeNodes.map(node => node.id))

  // Build route segments between consecutive nodes
  const routeSegments = routeNodes
    .slice(0, -1)
    .map((node, index) => ({
      from: node,
      to: routeNodes[index + 1]
    }))
    .filter(({ from, to }) =>
      from.building === building &&
      from.floor === floor &&
      to.building === building &&
      to.floor === floor
    )

  // Determine whether a node has been closed
  function isNodeClosed(node) {
    return (
      node.is_active === false ||
      closures.some(closure =>
        closure.kind === 'node' &&
        closure.what === node.id
      )
    )
  }

  // Draw GeoJSON LineString and MultiLineString connections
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
        points={line
          .map(([x, y]) => `${x},${y}`)
          .join(' ')}
        fill="none"
        stroke="#64748b"
        strokeOpacity="0.4"
        strokeWidth="2"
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

        {loading && (
          <span className="map-loading">
            Loading map connections...
          </span>
        )}
      </div>

      {mapError && (
        <div className="map-error">
          Unable to load map connections: {mapError}
        </div>
      )}

      <div className="map-canvas">

        {/* Floor plan image determines the map's aspect ratio */}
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

        {/* Overlay fills the exact same displayed area as the image */}
        {planUrl && (
          <svg
            className="map-overlay"
            viewBox="0 0 1000 1000"
            preserveAspectRatio="none"
            role="img"
            aria-label={`${building} floor ${floor} navigation map`}
          >
            {/* Hallways and floor connections */}
            <g className="map-edges">
              {edges.map((feature, index) =>
                renderEdge(feature, index)
              )}
            </g>

            {/* Highlighted route */}
            <g className="route-lines">
              {routeSegments.map(({ from, to }, index) => (
                <line
                  key={index}
                  x1={from.canvas_x}
                  y1={from.canvas_y}
                  x2={to.canvas_x}
                  y2={to.canvas_y}
                  stroke="#2563eb"
                  strokeWidth="12"
                  strokeLinecap="round"
                  strokeOpacity="0.75"
                />
              ))}
            </g>

            {/* Campus locations */}
            <g className="map-nodes">
              {floorNodes.map(node => {
                const isStart = node.id === start
                const isGoal = node.id === goal
                const isOnRoute = routeIds.has(node.id)
                const isClosed = isNodeClosed(node)
                const isActive = node.id === activeNodeId

                let fill = '#64748b'

                if (isClosed) {
                  fill = '#dc2626'
                } else if (isStart) {
                  fill = '#16a34a'
                } else if (isGoal) {
                  fill = '#dc2626'
                } else if (isOnRoute) {
                  fill = '#2563eb'
                }

                return (
                  <g key={node.id} className="map-node">
                    {isActive && (
                      <circle
                        cx={node.canvas_x}
                        cy={node.canvas_y}
                        r="16"
                        fill="none"
                        stroke="#f59e0b"
                        strokeWidth="4"
                      />
                    )}
                    <circle
                      cx={node.canvas_x}
                      cy={node.canvas_y}
                      r={isStart || isGoal ? 12 : 7}
                      fill={fill}
                      stroke="#ffffff"
                      strokeWidth="2"
                    />

                    <title>
                      {node.label}
                      {isClosed ? ' (Closed)' : ''}
                    </title>
                  </g>
                )
              })}
            </g>
          </svg>
        )}

        {/* Map labels */}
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
        {route?.found && (
          <span>{routeNodes.length} route stops</span>
        )}
      </div>
    </div>
  )
}