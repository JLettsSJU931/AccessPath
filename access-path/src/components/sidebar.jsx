
import { useState } from 'react'

// Searchable location selector
function LocationSearch({
  label,
  placeholder,
  nodes,
  value,
  onChange
}) {
  const [search, setSearch] = useState('')
  const [isOpen, setIsOpen] = useState(false)

  const selectedNode = nodes.find(node => node.id === value)

  const selectedLabel = selectedNode
    ? `${selectedNode.label} (${selectedNode.building} - Floor ${selectedNode.floor})`
    : ''

  const displayedSearch = value ? selectedLabel : search

  const filteredNodes = nodes.filter(node => {
    const searchText = displayedSearch.toLowerCase()

    return (
      node.label.toLowerCase().includes(searchText) ||
      node.building.toLowerCase().includes(searchText) ||
      String(node.id).toLowerCase().includes(searchText)
    )
  }).slice(0, 10)

  function selectNode(node) {
    setSearch('')
    setIsOpen(false)
    onChange(node.id)
  }

  return (
    <div className="location-search">
      <label>{label}</label>

      <input
        type="text"
        value={displayedSearch}
        placeholder={placeholder}
        onChange={event => {
          setSearch(event.target.value)
          setIsOpen(true)

          if (value) {
            onChange('')
          }
        }}
        onFocus={() => setIsOpen(true)}
        onBlur={() => {
          setTimeout(() => setIsOpen(false), 150)
        }}
      />

      {isOpen && displayedSearch.trim() && (
        <div className="location-suggestions">
          {filteredNodes.length > 0 ? (
            filteredNodes.map(node => (
              <button
                type="button"
                key={node.id}
                onMouseDown={() => selectNode(node)}
                className="location-suggestion"
              >
                <strong>{node.label}</strong>
                <span>
                  {node.building} - Floor {node.floor}
                </span>
              </button>
            ))
          ) : (
            <div className="no-results">
              No matching locations found.
            </div>
          )}
        </div>
      )}
    </div>
  )
}


// Route directions
function RouteDirections({
  route,
  loading,
  onActiveNodeChange
}) {
  const [currentStep, setCurrentStep] = useState(0)

  const directions = route?.directions || []

  return (
    <section className="sidebar-section directions-section">
      <h3>Direction Steps</h3>

      {loading ? (
        <p>Calculating your route...</p>
      ) : !route ? (
        <p className="empty-message">
          Select a starting location and destination
          to find your route.
        </p>
      ) : !route.found ? (
        <p className="empty-message">
          No route was found. Try another destination
          or change your accessibility settings.
        </p>
      ) : directions.length === 0 ? (
        <p className="empty-message">
          No direction steps are available for this route.
        </p>
      ) : (
        <>
          <div className="route-summary">
            <strong>Route Found</strong>

            {route.distance != null && (
              <span>
                Distance: {Number(route.distance).toFixed(1)}
              </span>
            )}

            {route.nodes_expanded != null && (
              <span>
                Nodes explored: {route.nodes_expanded}
              </span>
            )}
          </div>

          <div className="direction-list">
            {directions.map((direction, index) => (
              <button
                type="button"
                key={index}
                className={`direction-step ${
                  currentStep === index ? 'active-step' : ''
                }`}
                onClick={() => {
                  setCurrentStep(index)

                  onActiveNodeChange?.(
                    route.direction_node_ids?.[index] ?? null
                  )
                }}
              >
                <strong>Step {index + 1}:</strong>
                <span>{direction}</span>
              </button>
            ))}
          </div>

          <div className="direction-navigation">
            <button
              type="button"
              disabled={currentStep <= 0}
              onClick={() => {
                const previousStep = Math.max(0, currentStep - 1)
                setCurrentStep(previousStep)

                const nodeId = route.direction_node_ids?.[previousStep] ?? null
                onActiveNodeChange?.(nodeId)

                console.log('Previous step:', previousStep, 'Node:', nodeId)
              }}
            >
              ← Back
            </button>

            <span>
              Step {currentStep + 1} of {directions.length}
            </span>

            <button
              type="button"
              disabled={currentStep >= directions.length - 1}
              onClick={() => {
                const nextStep = Math.min(directions.length - 1, currentStep + 1)
                setCurrentStep(nextStep)

                const nodeId = route.direction_node_ids?.[nextStep] ?? null
                onActiveNodeChange?.(nodeId)

                console.log('Next step:', nextStep, 'Node:', nodeId)
              }}
            >
              Next →
            </button>
          </div>
        </>
      )}
    </section>
  )
}


// Main sidebar
export default function Sidebar({
  nodes = [],
  start,
  goal,
  onStartChange,
  onGoalChange,

  accessible,
  onAccessibleChange,

  algorithm,
  onAlgorithmChange,

  route,
  loading = false,

  closures = [],
  onReportBarrier,
  onActiveNodeChange
}) {
  const startNode = nodes.find(node => node.id === start)
  const goalNode = nodes.find(node => node.id === goal)

  return (
    <aside className="sidebar">

      {/* Header */}
      <div className="sidebar-header">
        <h2>AccessPath</h2>
        <p>SJU Campus Navigation</p>
      </div>

      {/* Location Selection */}
      <section className="sidebar-section">
        <h3>Find Your Destination</h3>

        <LocationSearch
          label="From:"
          placeholder="Starting location"
          nodes={nodes}
          value={start}
          onChange={onStartChange}
        />

        <LocationSearch
          label="To:"
          placeholder="Destination"
          nodes={nodes}
          value={goal}
          onChange={onGoalChange}
        />

        {startNode && goalNode && (
          <div className="selected-route">
            <span>From: {startNode.label}</span>
            <span>To: {goalNode.label}</span>
          </div>
        )}
      </section>

      {/* Accessibility Settings */}
      <section className="sidebar-section">
        <h3>Route Settings</h3>

        <label className="accessibility-toggle">
          <input
            type="checkbox"
            checked={accessible}
            onChange={event =>
              onAccessibleChange(event.target.checked)
            }
          />

          <span>
            <strong>ADA Accessible Only</strong>
            <small>No stairs; prefer accessible routes.</small>
          </span>
        </label>

        <div className="algorithm-selector">
          <label htmlFor="algorithm">Routing Algorithm</label>

          <select
            id="algorithm"
            value={algorithm}
            onChange={event =>
              onAlgorithmChange(event.target.value)
            }
          >
            <option value="astar">A* Search</option>
            <option value="dijkstra">Dijkstra's Algorithm</option>
          </select>
        </div>
      </section>

      {/* Map Legend */}
      <section className="sidebar-section">
        <h3>Map Legend</h3>

        <div className="legend-item">
          <span className="legend-marker start-marker">●</span>
          <span>Starting Location</span>
        </div>

        <div className="legend-item">
          <span className="legend-marker destination-marker">●</span>
          <span>Destination</span>
        </div>

        <div className="legend-item">
          <span className="legend-marker transition-marker">↕</span>
          <span>Transition (Elevator/Ramp)</span>
        </div>

        <div className="legend-item">
          <span className="legend-marker route-marker">━</span>
          <span>Active Route</span>
        </div>

        <div className="legend-item">
          <span className="legend-marker closed-marker">●</span>
          <span>Closed Location</span>
        </div>
      </section>

      {/* Report Barrier */}
      <section className="sidebar-section">
        <button
          type="button"
          className="report-barrier-button"
          onClick={onReportBarrier}
        >
          Report Barrier
        </button>

        <p className="section-description">
          Report blocked hallways, broken elevators,
          or other accessibility issues.
        </p>
      </section>

      {/* Route Directions */}
      <RouteDirections
        route={route}
        loading={loading}
        onActiveNodeChange={onActiveNodeChange}
      />

      {/* Current Closures */}
      {closures.length > 0 && (
        <section className="sidebar-section">
          <h3>Current Closures</h3>

          {closures.map((closure, index) => (
            <div className="closure-item" key={index}>
              <strong>{closure.kind.toUpperCase()}</strong>
              <span>{closure.what}</span>
              <small>{closure.description}</small>
            </div>
          ))}
        </section>
      )}

      {/* Footer */}
      <footer className="sidebar-footer">
        AccessPath · Saint Joseph's University
      </footer>

    </aside>
  )
}