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
  const [displayScale, setDisplayScale] = useState('100')
  const [highContrastMode, setHighContrastMode] = useState(false)
  const [reducedMotion, setReducedMotion] = useState(false)
  const [isA11yMenuOpen, setIsA11yMenuOpen] = useState(false)
  const [workspaceTab, setWorkspaceTab] = useState('map')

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

  useEffect(() => {
    document.documentElement.style.fontSize = `${displayScale}%`
    document.body.classList.toggle('a11y-high-contrast', highContrastMode)
    document.body.classList.toggle('a11y-reduced-motion', reducedMotion)
  }, [displayScale, highContrastMode, reducedMotion])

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
    // Group consecutive nodes by (building, floor)
    const rawRuns = []
    for (const node of route.path) {
      const floorNum = Number(node.floor)
      const last = rawRuns[rawRuns.length - 1]
      if (!last || last.building !== node.building || last.floor !== floorNum) {
        rawRuns.push({ building: node.building, floor: floorNum, nodes: [node] })
      } else {
        last.nodes.push(node)
      }
    }

    // Keep only runs where the user actually starts, ends, or walks horizontally on that floor
    // (skip single-node elevator/stair pass-through hops)
    const activeRuns = rawRuns.filter((run, idx) => {
      if (idx === 0 || idx === rawRuns.length - 1) return true
      return run.nodes.length > 1
    })

    for (const run of activeRuns) {
      const bldgObj = buildings.find(b => b.name === run.building)
      const floorObj = bldgObj?.floors?.find(f => Number(f.floor) === run.floor)
      const prev = routeLegs[routeLegs.length - 1]
      if (!prev || prev.building !== run.building || prev.floor !== run.floor) {
        routeLegs.push({
          building: run.building,
          floor: run.floor,
          label: `${run.building} · ${floorObj?.label || `Floor ${run.floor}`}`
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
      <a href="#main-workspace" className="skip-link">Skip to map & route</a>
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

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', position: 'relative' }}>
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

            <button
              type="button"
              aria-expanded={isA11yMenuOpen}
              aria-haspopup="dialog"
              onClick={() => setIsA11yMenuOpen(open => !open)}
              style={{
                minHeight: '44px',
                padding: '0.45rem 0.85rem',
                borderRadius: '10px',
                border: '1.5px solid #cbd5e1',
                backgroundColor: '#ffffff',
                color: '#0f172a',
                fontWeight: 600,
                fontSize: '0.9rem',
                cursor: 'pointer'
              }}
            >
              Display & Accessibility
            </button>

            {isA11yMenuOpen && (
              <div
                role="dialog"
                aria-label="Display and Accessibility Settings"
                style={{
                  position: 'absolute',
                  right: 0,
                  top: 'calc(100% + 0.5rem)',
                  width: '290px',
                  backgroundColor: '#ffffff',
                  border: '1.5px solid #94a3b8',
                  borderRadius: '12px',
                  boxShadow: '0 12px 28px rgba(15, 23, 42, 0.18)',
                  padding: '1rem',
                  zIndex: 50,
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '0.85rem'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <strong style={{ fontSize: '0.95rem' }}>Display & Accessibility</strong>
                  <button
                    type="button"
                    onClick={() => setIsA11yMenuOpen(false)}
                    aria-label="Close accessibility settings"
                    style={{ minWidth: '36px', minHeight: '36px', border: '1px solid #cbd5e1', borderRadius: '6px', background: '#f8fafc', cursor: 'pointer' }}
                  >
                    ✕
                  </button>
                </div>

                <div>
                  <div style={{ fontSize: '0.85rem', fontWeight: 600, marginBottom: '0.35rem' }}>Text Size</div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.35rem' }}>
                    {[
                      { id: '100', label: '100%' },
                      { id: '115', label: '115%' },
                      { id: '130', label: '130%' }
                    ].map(preset => (
                      <button
                        key={preset.id}
                        type="button"
                        aria-pressed={displayScale === preset.id}
                        onClick={() => setDisplayScale(preset.id)}
                        style={{
                          minHeight: '40px',
                          borderRadius: '8px',
                          border: displayScale === preset.id ? '2px solid #991b1b' : '1px solid #cbd5e1',
                          backgroundColor: displayScale === preset.id ? '#fef2f2' : '#ffffff',
                          color: '#0f172a',
                          fontWeight: 700,
                          cursor: 'pointer'
                        }}
                      >
                        {preset.label}
                      </button>
                    ))}
                  </div>
                </div>

                <label style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', cursor: 'pointer', fontSize: '0.9rem', fontWeight: 500 }}>
                  <input
                    type="checkbox"
                    checked={highContrastMode}
                    onChange={e => setHighContrastMode(e.target.checked)}
                  />
                  High Contrast Theme
                </label>

                <label style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', cursor: 'pointer', fontSize: '0.9rem', fontWeight: 500 }}>
                  <input
                    type="checkbox"
                    checked={reducedMotion}
                    onChange={e => setReducedMotion(e.target.checked)}
                  />
                  Reduce Motion
                </label>
              </div>
            )}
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

        <div
          id="main-workspace"
          role="tablist"
          aria-label="Navigation view mode"
          style={{
            display: 'flex',
            gap: '0.5rem',
            borderBottom: '1.5px solid #cbd5e1',
            marginBottom: '0.75rem'
          }}
        >
          {[
            { id: 'map', label: '1. Interactive Floor Plan' },
            { id: 'cards', label: '2. Plain-English Route Cards' }
          ].map(tab => {
            const selected = workspaceTab === tab.id
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={selected}
                onClick={() => setWorkspaceTab(tab.id)}
                style={{
                  minHeight: '44px',
                  padding: '0.5rem 1rem',
                  border: 'none',
                  borderBottom: selected ? '3px solid #991b1b' : '3px solid transparent',
                  backgroundColor: selected ? '#ffffff' : 'transparent',
                  color: selected ? '#991b1b' : '#334155',
                  fontWeight: 700,
                  fontSize: '0.95rem',
                  cursor: 'pointer'
                }}
              >
                {tab.label}
              </button>
            )
          })}
        </div>

        {workspaceTab === 'cards' ? (
          <section
            aria-label="Accessible step-by-step route summary"
            style={{
              backgroundColor: '#ffffff',
              border: '1.5px solid #cbd5e1',
              borderRadius: '12px',
              padding: '1.25rem',
              maxWidth: '72ch'
            }}
          >
            <h2 style={{ marginTop: 0, fontSize: '1.25rem', color: '#0f172a' }}>
              Accessible Turn-by-Turn Route Summary
            </h2>
            {!route ? (
              <p style={{ color: '#334155' }}>
                Choose a starting location and destination on the left (or click <strong>Mic</strong> to speak a room number) to generate large-print accessible directions.
              </p>
            ) : !route.found ? (
              <div style={{ padding: '1rem', borderRadius: '10px', backgroundColor: '#fef2f2', border: '1.5px solid #fca5a5', color: '#7f1d1d' }}>
                <strong>No ADA-Compliant Route Available</strong>
                <p style={{ marginBottom: 0 }}>
                  An elevator or accessible corridor along this path is currently closed. Check <strong>Current Closures</strong> or uncheck <em>ADA Accessible Only</em> if stairs are an option.
                </p>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                  <span style={{ padding: '0.35rem 0.7rem', borderRadius: '999px', backgroundColor: '#dcfce7', color: '#14532d', fontWeight: 700, fontSize: '0.88rem' }}>
                    ✓ {accessible ? 'ADA Verified (No Stairs)' : 'Stair-Permitted Route'}
                  </span>
                  {route.distance != null && (
                    <span style={{ padding: '0.35rem 0.7rem', borderRadius: '999px', backgroundColor: '#f1f5f9', color: '#0f172a', fontWeight: 600, fontSize: '0.88rem' }}>
                      Distance: {Number(route.distance).toFixed(0)} units
                    </span>
                  )}
                </div>

                <ol style={{ paddingLeft: '1.25rem', display: 'flex', flexDirection: 'column', gap: '0.65rem', margin: 0 }}>
                  {(route.directions || []).map((stepText, idx) => (
                    <li
                      key={idx}
                      style={{
                        padding: '0.85rem 1rem',
                        borderRadius: '10px',
                        border: '1.5px solid #cbd5e1',
                        backgroundColor: '#f8fafc',
                        fontSize: '1rem',
                        lineHeight: 1.55,
                        color: '#0f172a'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
                        <span>{stepText}</span>
                        <button
                          type="button"
                          onClick={() => {
                            handleSelectDirectionStep(idx, stepText)
                            setWorkspaceTab('map')
                          }}
                          style={{
                            minHeight: '40px',
                            padding: '0.3rem 0.75rem',
                            borderRadius: '8px',
                            border: '1.5px solid #2563eb',
                            backgroundColor: '#eff6ff',
                            color: '#1d4ed8',
                            fontWeight: 700,
                            fontSize: '0.85rem',
                            cursor: 'pointer'
                          }}
                        >
                          Show on Map →
                        </button>
                      </div>
                    </li>
                  ))}
                </ol>
              </div>
            )}
          </section>
        ) : (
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
        )}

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
