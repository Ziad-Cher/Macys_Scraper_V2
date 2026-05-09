import React, { useState, useEffect } from 'react'
import Dashboard from './components/Dashboard'
import ScraperControls from './components/ScraperControls'
import FileManager from './components/FileManager'
import LogViewer from './components/LogViewer'
import Settings from './components/Settings'
import websocketService from './services/websocket'

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard')
  const [isConnected, setIsConnected] = useState(false)

  useEffect(() => {
    // Connect to WebSocket on mount
    websocketService.connect()
      .then(() => setIsConnected(true))
      .catch((error) => console.error('Failed to connect:', error))

    return () => {
      websocketService.disconnect()
    }
  }, [])

  return (
    <div className="app-container">
      {/* Header */}
      <header className="header">
        <h1>
          📊 Macy's Scraper Manager
          <span style={{ marginLeft: 'auto', fontSize: '0.875rem', marginRight: '1rem' }}>
            {isConnected ? '🟢 Connected' : '🔴 Disconnected'}
          </span>
        </h1>
      </header>

      {/* Main Content */}
      <div className="main-content">
        {/* Sidebar */}
        <aside className="sidebar">
          <div className="sidebar-section">
            <div className="sidebar-title">Navigation</div>
            <div
              className={`sidebar-item ${activeTab === 'dashboard' ? 'active' : ''}`}
              onClick={() => setActiveTab('dashboard')}
            >
              📈 Dashboard
            </div>
            <div
              className={`sidebar-item ${activeTab === 'controls' ? 'active' : ''}`}
              onClick={() => setActiveTab('controls')}
            >
              ⚙️ Scraper
            </div>
            <div
              className={`sidebar-item ${activeTab === 'files' ? 'active' : ''}`}
              onClick={() => setActiveTab('files')}
            >
              📁 Files
            </div>
            <div
              className={`sidebar-item ${activeTab === 'logs' ? 'active' : ''}`}
              onClick={() => setActiveTab('logs')}
            >
              📋 Logs
            </div>
            <div
              className={`sidebar-item ${activeTab === 'settings' ? 'active' : ''}`}
              onClick={() => setActiveTab('settings')}
            >
              ⚙️ Settings
            </div>
          </div>
        </aside>

        {/* Content Area */}
        <div className="content-area">
          {activeTab === 'dashboard' && <Dashboard />}
          {activeTab === 'controls' && <ScraperControls />}
          {activeTab === 'files' && <FileManager />}
          {activeTab === 'logs' && <LogViewer />}
          {activeTab === 'settings' && <Settings />}
        </div>
      </div>
    </div>
  )
}
