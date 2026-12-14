
import { useEffect, useState } from 'react'

// Searchable location selector
function VoiceInputButton({ label, onTranscript }) {
  const [listening, setListening] = useState(false)
  const SpeechRecognition =
    typeof window !== 'undefined'
      ? window.SpeechRecognition || window.webkitSpeechRecognition
      : null

  if (!SpeechRecognition) return null

  function handleVoiceClick() {
    if (listening) return
    const recognition = new SpeechRecognition()
    recognition.lang = 'en-US'
    recognition.interimResults = false
    recognition.maxAlternatives = 1
    setListening(true)
    recognition.onresult = event => {
      const spoken = event.results?.[0]?.[0]?.transcript || ''
      if (spoken) onTranscript(spoken.replace(/\.$/, '').trim())
    }
    recognition.onerror = () => setListening(false)
    recognition.onend = () => setListening(false)
    recognition.start()
  }

  return (
    <button
      type="button"
      onClick={handleVoiceClick}
      aria-label={`Speak ${label}`}
      title={`Speak ${label}`}
      style={{
        minWidth: '44px',
        minHeight: '44px',
        borderRadius: '8px',
        border: listening ? '2px solid #991b1b' : '1.5px solid #cbd5e1',
        backgroundColor: listening ? '#fef2f2' : '#f8fafc',
        color: listening ? '#991b1b' : '#0f172a',
        fontWeight: 700,
        fontSize: '0.85rem',
        cursor: 'pointer',
        flexShrink: 0
      }}
    >
      {listening ? '●' : 'Mic'}
    </button>
  )
}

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
function RouteDirections({ route, loading, onSelectStep }) {
  const [currentStep, setCurrentStep] = useState(0)

  const directions = route?.directions || []

  useEffect(() => {
    setCurrentStep(0)
  }, [route])

  function selectStep(nextIndex) {
    if (nextIndex < 0 || nextIndex >= directions.length) return
    setCurrentStep(nextIndex)
    onSelectStep?.(nextIndex, directions[nextIndex])
  }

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
                onClick={() => selectStep(index)}
              >
                <strong>Step {index + 1}:</strong>
                <span>{direction}</span>
              </button>
            ))}
          </div>

          <div className="direction-navigation">
            <button
              type="button"
              disabled={currentStep === 0}
              onClick={() => selectStep(currentStep - 1)}
            >
              ← Back
            </button>

            <span>
              Step {currentStep + 1} of {directions.length}
            </span>

            <button
              type="button"
              disabled={currentStep === directions.length - 1}
              onClick={() => selectStep(currentStep + 1)}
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
  hazards = [],
  onResolveHazard,
  onReportBarrier,
  onSelectStep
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
          <span className="legend-marker closed-marker">✕</span>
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
        key={route?.path?.map(node => node.id).join('-') || 'no-route'}
        route={route}
        loading={loading}
      />

      {/* Current Closures */}
      {(closures.length > 0 || hazards.length > 0) && (
        <section className="sidebar-section">
          <h3>Current Closures</h3>

          {closures.map((closure, index) => {
            const matchingHazard = hazards.find(
              h =>
                h.affected_node_id === closure.what ||
                String(h.id) === String(closure.hazard_id) ||
                (h.description && h.description === closure.description)
            )
            return (
              <div className="closure-item" key={index}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem' }}>
                  <strong>{closure.kind.toUpperCase()}</strong>
                  {matchingHazard && onResolveHazard && (
                    <button
                      type="button"
                      onClick={() => onResolveHazard(matchingHazard.id)}
                      style={{
                        padding: '0.2rem 0.55rem',
                        fontSize: '0.75rem',
                        fontWeight: 600,
                        borderRadius: '6px',
                        border: '1px solid #16a34a',
                        backgroundColor: '#f0fdf4',
                        color: '#15803d',
                        cursor: 'pointer'
                      }}
                    >
                      Mark Resolved
                    </button>
                  )}
                </div>
                <span>{closure.what}</span>
                {closure.description && <small>{closure.description}</small>}
              </div>
            )
          })}
        </section>
      )}

      {/* Footer */}
      <footer className="sidebar-footer">
        AccessPath · Saint Joseph's University
      </footer>

    </aside>
  )
}