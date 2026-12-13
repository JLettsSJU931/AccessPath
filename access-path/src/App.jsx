import { useState, useEffect } from 'react'

import Sidebar from './components/sidebar.jsx'
import CampusMap from './components/CampusMap'

import {
  getHealth,
  getBuildings,
  getNodes,
  getRoute,
  getClosures,
  getHazards,
  reportHazard,
  resolveHazard
} from './services/api'

import './App.css'

export default function App() {
  const [health, setHealth] = useState(null)
  const [buildings, setBuildings] = useState([])
  const [nodes, setNodes] = useState([])
  const [closures, setClosures] = useState([])
  const [hazards, setHazards] = useState([])

  const [start, setStart] = useState('')
  const [goal, setGoal] = useState('')
  const [accessible, setAccessible] = useState(true)
  const [algorithm, setAlgorithm] = useState('astar')

  const [selectedBuilding, setSelectedBuilding] = useState('')
  const [selectedFloor, setSelectedFloor] = useState(null)

  const [route, setRoute] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [isBarrierModalOpen, setIsBarrierModalOpen] = useState(false)
  const [barrierType, setBarrierType] = useState('broken_elevator')
  const [barrierNodeId, setBarrierNodeId] = useState('')
  const [barrierDescription, setBarrierDescription] = useState('')
  const [submittingBarrier, setSubmittingBarrier] = useState(false)

  useEffect(() => {
    async function loadApplication() {
      try {
        setError('')

        const [
          healthData,
          buildingData,
          nodeData,
          closureData,
          hazardData
        ] = await Promise.all([
          getHealth(),
          getBuildings(),
          getNodes(),
          getClosures(),
          getHazards({ status: 'active' }).catch(() => [])
        ])

        setHealth(healthData)
        setBuildings(buildingData)
        setNodes(nodeData)
        setClosures(closureData)
        setHazards(hazardData)

        if (buildingData.length > 0) {
          const firstBuilding = buildingData[0]
          setSelectedBuilding(firstBuilding.name)
          if (firstBuilding.floors.length > 0) {
            setSelectedFloor(firstBuilding.floors[0].floor)
          }
        }
      } catch (err) {
        setError(`Unable to connect to AccessPath: ${err.message}`)
      }
    }

    loadApplication()
  }, [])

  const currentBuilding = buildings.find(
    building => building.name === selectedBuilding
  )
  const floors = currentBuilding?.floors || []
  const currentFloor = floors.find(
    floor => floor.floor === selectedFloor
  )

  useEffect(() => {
    let cancelled = false

    async function calculateRoute() {
      if (!start || !goal) {
        setRoute(null)
        setLoading(false)
        return
      }

      setLoading(true)
      setError('')

      try {
        const avoid = closures
          .filter(closure => closure.kind === 'node')
          .map(closure => closure.what)

        const result = await getRoute({
          start,
          goal,
          accessible,
          algorithm,
          avoid
        })

        if (!cancelled) {
          setRoute(result)
          if (result?.found && Array.isArray(result.path) && result.path.length > 0) {
            const firstNode = result.path[0]
            if (firstNode.building) {
              setSelectedBuilding(firstNode.building)
            }
            if (firstNode.floor !== undefined && firstNode.floor !== null) {
              setSelectedFloor(Number(firstNode.floor))
            }
          }
        }
      } catch (err) {
        if (!cancelled) {
          setRoute(null)
          setError(`Route calculation failed: ${err.message}`)
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    calculateRoute()
    return () => {
      cancelled = true
    }
  }, [start, goal, accessible, algorithm, closures])

  function handleSelectDirectionStep(stepIndex, directionText) {
    if (!route?.found || !Array.isArray(route.path) || route.path.length === 0) return

    const text = String(directionText || '')
    const buildingNames = buildings.map(b => b.name)
    const matchedBuilding = buildingNames.find(name =>
      new RegExp(`\\b${name}\\b`, 'i').test(text)
    )

    let matchedFloor = null
    const floorNumMatch = text.match(/\bFloor\s+(\d+)\b/i)
    if (floorNumMatch) {
      const rawNum = Number(floorNumMatch[1])
      const targetBldg = matchedBuilding || selectedBuilding
      if (targetBldg === 'Barbelin' && rawNum === 3) {
        matchedFloor = 4
      } else {
        matchedFloor = rawNum
      }
    } else if (/\bMezzanine\b/i.test(text)) {
      matchedFloor = 3
    } else if (/\b(Ground|Basement)\b/i.test(text)) {
      matchedFloor = 0
    }

    const totalSteps = Math.max((route.directions?.length || 1) - 1, 1)
    const ratio = Math.min(Math.max(stepIndex / totalSteps, 0), 1)
    const approxNode =
      route.path[Math.round(ratio * (route.path.length - 1))] || route.path[0]

    const targetBuilding = matchedBuilding || approxNode.building
    const targetFloor =
      matchedFloor !== null ? matchedFloor : Number(approxNode.floor)

    if (targetBuilding && targetBuilding !== selectedBuilding) {
      setSelectedBuilding(targetBuilding)
    }
    if (!Number.isNaN(targetFloor) && targetFloor !== selectedFloor) {
      setSelectedFloor(targetFloor)
    }
  }

  const routeLegs = []
  if (route?.found && Array.isArray(route.path)) {
    for (const node of route.path) {
      const floorNum = Number(node.floor)
      const last = routeLegs[routeLegs.length - 1]
      if (!last || last.building !== node.building || last.floor !== floorNum) {
        const bldgObj = buildings.find(b => b.name === node.building)
        const floorObj = bldgObj?.floors?.find(f => Number(f.floor) === floorNum)
        routeLegs.push({
          building: node.building,
          floor: floorNum,
          label: `${node.building} · ${floorObj?.label || `Floor ${floorNum}`}`
        })
      }
    }
  }

  function handleBuildingChange(event) {
    const buildingName = event.target.value
    setSelectedBuilding(buildingName)

    const building = buildings.find(item => item.name === buildingName)
    if (building?.floors.length > 0) {
      setSelectedFloor(building.floors[0].floor)
    } else {
      setSelectedFloor(null)
    }
  }

  async function refreshClosures() {
    try {
      const [closureData, hazardData, healthData] = await Promise.all([
        getClosures(),
        getHazards({ status: 'active' }).catch(() => []),
        getHealth()
      ])
      setClosures(closureData)
      setHazards(hazardData)
      setHealth(healthData)
    } catch (err) {
      setError(`Unable to refresh closures: ${err.message}`)
    }
  }

  function handleReportBarrier() {
    const floorNodes = nodes.filter(
      n => n.building === selectedBuilding && n.floor === selectedFloor
    )
    setBarrierNodeId(floorNodes[0]?.id || '')
    setBarrierDescription('')
    setIsBarrierModalOpen(true)
  }

  async function handleSubmitBarrier(event) {
    event.preventDefault()
    const targetNode = nodes.find(n => n.id === barrierNodeId)
    if (!targetNode) return

    setSubmittingBarrier(true)
    setError('')
    try {
      await reportHazard({
        building: targetNode.building,
        floor: targetNode.floor,
        canvas_x: targetNode.canvas_x,
        canvas_y: targetNode.canvas_y,
        hazard_type: barrierType,
        description: barrierDescription
      })
      setIsBarrierModalOpen(false)
      await refreshClosures()
    } catch (err) {
      setError(`Failed to report barrier: ${err.message}`)
    } finally {
      setSubmittingBarrier(false)
    }
  }

  async function handleResolveHazard(hazardId) {
    try {
      await resolveHazard(hazardId)
      await refreshClosures()
    } catch (err) {
      setError(`Failed to resolve hazard: ${err.message}`)
    }
  }

  return (
    <div className="app-container">
      <Sidebar
        nodes={nodes}
        start={start}
        goal={goal}
        onStartChange={setStart}
        onGoalChange={setGoal}
        accessible={accessible}
        onAccessibleChange={setAccessible}
        algorithm={algorithm}
        onAlgorithmChange={setAlgorithm}
        route={route}
        loading={loading}
        closures={closures}
          hazards={hazards}
          onResolveHazard={handleResolveHazard}
        onReportBarrier={handleReportBarrier}
          onSelectStep={handleSelectDirectionStep}
      />

      <main className="main-content">
        <header className="top-bar">
          <div>
            <h1>Campus Map</h1>
            <p>Find accessible routes around campus.</p>
          </div>

          <div className="backend-status">
            <span
              className={
                health?.status === 'ok'
                  ? 'status-indicator online'
                  : 'status-indicator offline'
              }
            />
            {health?.status === 'ok'
              ? 'Backend Connected'
              : 'Backend Status Unknown'}
          </div>
        </header>

        {error && <div className="error-message">{error}</div>}

        <div className="map-toolbar">
          <div className="toolbar-group">
            <label htmlFor="building-select">Building</label>
            <select
              id="building-select"
              value={selectedBuilding}
              onChange={handleBuildingChange}
              disabled={buildings.length === 0}
            >
              {buildings.map(building => (
                <option key={building.name} value={building.name}>
                  {building.name}
                </option>
              ))}
            </select>
          </div>

          <div className="toolbar-group">
            <label htmlFor="floor-select">Floor</label>
            <select
              id="floor-select"
              value={selectedFloor ?? ''}
              onChange={event => setSelectedFloor(Number(event.target.value))}
              disabled={floors.length === 0}
            >
              {floors.map(floor => (
                <option key={floor.floor} value={floor.floor}>
                  {floor.label}
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            className="refresh-button"
            onClick={refreshClosures}
          >
            Refresh Closures
          </button>

          {routeLegs.length > 1 && (
            <div
              className="route-legs"
              style={{
                display: 'flex',
                flexWrap: 'wrap',
                gap: '0.4rem',
                alignItems: 'center',
                marginLeft: 'auto'
              }}
            >
              {routeLegs.map((leg, idx) => {
                const isActiveLeg =
                  leg.building === selectedBuilding && leg.floor === selectedFloor
                return (
                  <button
                    key={`${leg.building}-${leg.floor}-${idx}`}
                    type="button"
                    onClick={() => {
                      setSelectedBuilding(leg.building)
                      setSelectedFloor(leg.floor)
                    }}
                    style={{
                      padding: '0.35rem 0.65rem',
                      borderRadius: '999px',
                      border: isActiveLeg ? '1px solid #991b1b' : '1px solid #cbd5e1',
                      backgroundColor: isActiveLeg ? '#991b1b' : '#ffffff',
                      color: isActiveLeg ? '#ffffff' : '#1e293b',
                      fontSize: '0.8rem',
                      fontWeight: 600,
                      cursor: 'pointer'
                    }}
                  >
                    {idx + 1}. {leg.label}
                  </button>
                )
              })}
            </div>
          )}
        </div>

        <section className="map-section">
          {currentFloor ? (
            <CampusMap
              building={selectedBuilding}
              floor={selectedFloor}
              planUrl={currentFloor.plan_url}
              nodes={nodes}
              route={route}
              closures={closures}
              start={start}
              goal={goal}
            />
          ) : (
            <div className="map-placeholder">
              {buildings.length === 0
                ? 'Loading campus map...'
                : 'No floor plan available for this selection.'}
            </div>
          )}
        </section>

        {health && (
          <footer className="app-footer">
            <span>Nodes: {health.nodes}</span>
            <span>Connections: {health.edges}</span>
            <span>Active Closures: {health.closures}</span>
          </footer>
        )}
      </main>

      {isBarrierModalOpen && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0,0,0,0.55)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000
          }}
        >
          <form
            onSubmit={handleSubmitBarrier}
            style={{
              background: '#fff',
              padding: '1.5rem',
              borderRadius: '10px',
              width: '100%',
              maxWidth: '420px',
              display: 'flex',
              flexDirection: 'column',
              gap: '0.85rem'
            }}
          >
            <h3 style={{ margin: 0 }}>Report Accessibility Barrier</h3>

            <label>
              Barrier Type
              <select
                value={barrierType}
                onChange={e => setBarrierType(e.target.value)}
                style={{ width: '100%', padding: '0.5rem', marginTop: '0.25rem' }}
              >
                <option value="broken_elevator">Broken Elevator</option>
                <option value="blocked_entrance">Blocked Entrance / Ramp</option>
                <option value="blocked_hallway">Blocked Hallway / Construction</option>
              </select>
            </label>

            <label>
              Nearest Location ({selectedBuilding} - Floor {selectedFloor})
              <select
                value={barrierNodeId}
                onChange={e => setBarrierNodeId(e.target.value)}
                style={{ width: '100%', padding: '0.5rem', marginTop: '0.25rem' }}
              >
                {nodes
                  .filter(
                    n =>
                      n.building === selectedBuilding &&
                      n.floor === selectedFloor
                  )
                  .map(n => (
                    <option key={n.id} value={n.id}>
                      {n.label} ({n.type})
                    </option>
                  ))}
              </select>
            </label>

            <label>
              Details (optional)
              <input
                type="text"
                placeholder="e.g., Elevator out of service for maintenance"
                value={barrierDescription}
                onChange={e => setBarrierDescription(e.target.value)}
                style={{ width: '100%', padding: '0.5rem', marginTop: '0.25rem' }}
              />
            </label>

            {hazards.length > 0 && (
              <div style={{ fontSize: '0.85rem', borderTop: '1px solid #eee', paddingTop: '0.5rem' }}>
                <strong>Active Reported Hazards:</strong>
                {hazards.map(h => (
                  <div
                    key={h.id}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      marginTop: '0.35rem'
                    }}
                  >
                    <span>
                      {h.hazard_type.replace('_', ' ')} ({h.affected_node_id || `${h.building} F${h.floor}`})
                    </span>
                    <button
                      type="button"
                      onClick={() => handleResolveHazard(h.id)}
                      style={{ padding: '0.2rem 0.5rem', cursor: 'pointer' }}
                    >
                      Resolve
                    </button>
                  </div>
                ))}
              </div>
            )}

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.5rem', marginTop: '0.5rem' }}>
              <button
                type="button"
                onClick={() => setIsBarrierModalOpen(false)}
                style={{ padding: '0.5rem 1rem' }}
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={submittingBarrier || !barrierNodeId}
                style={{
                  padding: '0.5rem 1rem',
                  background: '#9e1b32',
                  color: '#fff',
                  border: 'none',
                  borderRadius: '6px'
                }}
              >
                {submittingBarrier ? 'Submitting...' : 'Submit Barrier'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
