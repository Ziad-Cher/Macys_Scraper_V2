import React, { useState, useEffect, useRef } from 'react'
import websocketService from '../services/websocket'

export default function LogViewer() {
  const [logs, setLogs] = useState([])
  const [filter, setFilter] = useState('all')
  const logsEndRef = useRef(null)

  useEffect(() => {
    // Subscribe to WebSocket logs
    const unsubscribe = websocketService.subscribe((message) => {
      setLogs((prev) => [...prev, message])
    })

    return unsubscribe
  }, [])

  useEffect(() => {
    // Auto-scroll to bottom
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  const filteredLogs = filter === 'all' ? logs : logs.filter((log) => log.level === filter)

  const clearLogs = () => {
    setLogs([])
  }

  const getLevelColor = (level) => {
    switch (level) {
      case 'ERROR':
        return 'text-danger'
      case 'WARNING':
        return 'text-warning'
      case 'SUCCESS':
        return 'text-success'
      default:
        return 'text-primary'
    }
  }

  return (
    <div className="card" style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <div className="card-title">📋 Real-time Logs</div>

      {/* Controls */}
      <div className="btn-group" style={{ marginBottom: '1rem' }}>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          style={{ padding: '0.5rem', borderRadius: '6px' }}
        >
          <option value="all">All Levels</option>
          <option value="INFO">Info</option>
          <option value="WARNING">Warning</option>
          <option value="ERROR">Error</option>
          <option value="DEBUG">Debug</option>
        </select>
        <button className="btn btn-secondary" onClick={clearLogs}>
          🗑️ Clear Logs
        </button>
      </div>

      {/* Logs Display */}
      <div
        style={{
          flex: 1,
          overflowY: 'auto',
          backgroundColor: 'var(--color-bg)',
          border: '1px solid var(--color-border)',
          borderRadius: '6px',
          padding: '0.75rem',
          fontFamily: 'monospace',
          fontSize: '0.8rem',
        }}
      >
        {filteredLogs.length === 0 ? (
          <p className="text-muted">No logs yet</p>
        ) : (
          filteredLogs.map((log, idx) => (
            <div
              key={idx}
              style={{
                marginBottom: '0.5rem',
                padding: '0.5rem',
                backgroundColor: 'rgba(99, 102, 241, 0.05)',
                borderLeft: `3px solid var(--color-${log.level === 'ERROR' ? 'danger' : log.level === 'WARNING' ? 'warning' : 'primary'})`,
              }}
            >
              <span style={{ color: 'var(--color-text-secondary)' }}>
                [{new Date(log.timestamp).toLocaleTimeString()}]
              </span>
              {' '}
              <span className={`badge badge-${log.level === 'ERROR' ? 'danger' : log.level === 'WARNING' ? 'warning' : log.level === 'SUCCESS' ? 'success' : 'info'}`}>
                {log.level}
              </span>
              {log.category && (
                <>
                  {' '}
                  <span style={{ color: 'var(--color-primary)' }}>[{log.category}]</span>
                </>
              )}
              {' '}
              <span>{log.message}</span>
            </div>
          ))
        )}
        <div ref={logsEndRef} />
      </div>

      <div style={{ marginTop: '0.5rem', fontSize: '0.8rem', color: 'var(--color-text-secondary)' }}>
        {logs.length} total logs
      </div>
    </div>
  )
}
