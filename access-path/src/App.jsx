import { useState, useEffect } from 'react'

import Sidebar from './components/sidebar.jsx'
import CampusMap from './components/CampusMap'

import {
  getHealth,
  getBuildings,
  getNodes,
  getRoute,
  getClosures
} from './services/api'

import './App.css'

export default function App() {
  // Backend data
  const [health, setHealth] = useState(null)
  const [buildings, setBuildings] = useState([])
  const [nodes, setNodes] = useState([])
  const [closures, setClosures] = useState([])

  // Navigation settings
  const [start, setStart] = useState('')
  const [goal, setGoal] = useState('')
  const [accessible, setAccessible] = useState(true)
  const [algorithm, setAlgorithm] = useState('astar')

  // Map settings
  const [selectedBuilding, setSelectedBuilding] = useState('')
  const [selectedFloor, setSelectedFloor] = useState(null)

  // Route and loading states
  const [route, setRoute] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [activeNodeId, setActiveNodeId] = useState(null)

  // --------------------------------
  // LOAD INITIAL BACKEND DATA
  // --------------------------------

  useEffect(() => {
    async function loadApplication() {
      try {
        setError('')

        const [
          healthData,
          buildingData,
          nodeData,
          closureData
        ] = await Promise.all([
          getHealth(),
          getBuildings(),
          getNodes(),
          getClosures()
        ])

        setHealth(healthData)
        setBuildings(buildingData)
        setNodes(nodeData)
        setClosures(closureData)

        // Select the first available building and floor
        if (buildingData.length > 0) {
          const firstBuilding = buildingData[0]

          setSelectedBuilding(firstBuilding.name)

          if (firstBuilding.floors.length > 0) {
            setSelectedFloor(firstBuilding.floors[0].floor)
          }
        }
      } catch (err) {
        setError(
          `Unable to connect to AccessPath: ${err.message}`
        )
      }
    }

    loadApplication()
  }, [])

  // --------------------------------
  // GET SELECTED BUILDING
  // --------------------------------

  const currentBuilding = buildings.find(
    building => building.name === selectedBuilding
  )

  const floors = currentBuilding?.floors || []

  const currentFloor = floors.find(
    floor => floor.floor === selectedFloor
  )

  // --------------------------------
  // CALCULATE ROUTE
  // --------------------------------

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
        console.log('Full route response:', result)
        console.log('Directions:', result.directions)
        console.log('Direction node IDs:', result.direction_node_ids)
        if (!cancelled) {
          setRoute(result)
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

  // --------------------------------
  // CHANGE BUILDING
  // --------------------------------

  function handleBuildingChange(event) {
    const buildingName = event.target.value

    setSelectedBuilding(buildingName)

    const building = buildings.find(
      item => item.name === buildingName
    )

    if (building?.floors.length > 0) {
      setSelectedFloor(building.floors[0].floor)
    } else {
      setSelectedFloor(null)
    }
  }

  // --------------------------------
  // REFRESH CLOSURES
  // --------------------------------

  async function refreshClosures() {
    try {
      const data = await getClosures()
      setClosures(data)
    } catch (err) {
      setError(`Unable to refresh closures: ${err.message}`)
    }
  }

  // --------------------------------
  // REPORT BARRIER
  // --------------------------------

  function handleReportBarrier() {
    alert(
      'Barrier reporting will be implemented in a future step.'
    )
  }
  function handleActiveNodeChange(nodeId) {
    setActiveNodeId(nodeId)

    const node = nodes.find(item => item.id === nodeId)

   if (!node) return

    setSelectedBuilding(node.building)
    setSelectedFloor(node.floor)
}
  // --------------------------------
  // RENDER APPLICATION
  // --------------------------------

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
        onReportBarrier={handleReportBarrier}
        onActiveNodeChange={handleActiveNodeChange}
      />

      <main className="main-content">

        {/* Top navigation bar */}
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

        {/* Error messages */}
        {error && (
          <div className="error-message">
            {error}
          </div>
        )}

        {/* Building and floor selectors */}
        <div className="map-toolbar">

          <div className="toolbar-group">
            <label htmlFor="building-select">
              Building: 
            </label>

            <select
              id="building-select"
              value={selectedBuilding}
              onChange={handleBuildingChange}
              disabled={buildings.length === 0}
            >
              {buildings.map(building => (
                <option
                  key={building.name}
                  value={building.name}
                >
                  {building.name}
                </option>
              ))}
            </select>
          </div>

          <div className="toolbar-group">
            <label htmlFor="floor-select">
              Floor: 
            </label>

            <select
              id="floor-select"
              value={selectedFloor ?? ''}
              onChange={event =>
                setSelectedFloor(Number(event.target.value))
              }
              disabled={floors.length === 0}
            >
              {floors.map(floor => (
                <option
                  key={floor.floor}
                  value={floor.floor}
                >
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

        </div>

        {/* Campus map */}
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
              activeNodeId={activeNodeId}
            />
          ) : (
            <div className="map-placeholder">
              {buildings.length === 0
                ? 'Loading campus map...'
                : 'No floor plan available for this selection.'}
            </div>
          )}

        </section>

        {/* Backend information */}
        {health && (
          <footer className="app-footer">
            <span>
              Nodes: {health.nodes}
            </span>

            <span>
              - -Connections: {health.edges}
            </span>

            <span>
              - -Active Closures: {health.closures}
            </span>
          </footer>
        )}

      </main>

    </div>
  )
}