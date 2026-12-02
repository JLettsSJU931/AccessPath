import React, { useState } from 'react';
import './App.css';

function App() {
  const [isOpen, setIsOpen] = useState(true);

  const toggleSidebar = () => {
    setIsOpen(!isOpen);
  };

  return (
    <div className="app-container">
      {/* Sidebar Section */}
      <aside className={`sidebar ${isOpen ? 'open' : 'closed'}`}>
        <div className="sidebar-header">
          {isOpen && <h2>My App</h2>}
          <button onClick={toggleSidebar} className="toggle-btn">
            {isOpen ? '«' : '»'}
          </button>
        </div>
        <div className="field">
          <label for="building_location">From: </label><br></br>
          <input type="text" id="building_location" name="building_location" placeholder="Enter Location" required/>
          <span id="building_locationError" class="error"></span>
        </div>
        <div className="field">
          <label for="building_location">To: </label><br></br>
          <input type="text" id="building_location" name="building_location" placeholder="Enter Location" required/>
          <span id="building_locationError" class="error"></span>
        </div>
        
      </aside>

      {/* Main Content Area */}
      <main className="main-content">
        <h1>Dashboard Content</h1>
        <p>Click the toggle button in the sidebar to collapse or expand it.</p>
      </main>
    </div>
  );
}

export default App;
