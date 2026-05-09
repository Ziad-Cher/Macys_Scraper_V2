import React, { useState, useEffect } from 'react'
import { scraperAPI, filesAPI } from '../services/api'

export default function Dashboard() {
  const [status, setStatus] = useState(null)
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true)
        const [statusRes, statsRes] = await Promise.all([
          scraperAPI.getStatus(),
          filesAPI.getStatistics(),
        ])
        setStatus(statusRes.data)
        setStats(statsRes.data)
      } catch (error) {
        console.error('Error fetching dashboard data:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchData()
    const interval = setInterval(fetchData, 2000) // Refresh every 2 seconds

    return () => clearInterval(interval)
  }, [])

  if (loading) return <div className="card">Loading...</div>

  return (
    <div className="content-area">
      <div className="card">
        <div className="card-title">📊 Current Status</div>
        <div className="grid-4">
          <div className="stat-card">
            <div className="stat-value">{status?.status || 'unknown'}</div>
            <div className="stat-label">Status</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{status?.products_found || 0}</div>
            <div className="stat-label">Products Found</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{status?.urls_processed || 0}</div>
            <div className="stat-label">URLs Processed</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{status?.urls_failed || 0}</div>
            <div className="stat-label">URLs Failed</div>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-title">📁 File Statistics</div>
        <div className="grid-3">
          <div className="stat-card">
            <div className="stat-value">{stats?.total_files || 0}</div>
            <div className="stat-label">Total Files</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{stats?.total_size_mb || 0} MB</div>
            <div className="stat-label">Total Size</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{Object.keys(stats?.categories || {}).length}</div>
            <div className="stat-label">Categories</div>
          </div>
        </div>
      </div>

      {stats?.categories && Object.keys(stats.categories).length > 0 && (
        <div className="card">
          <div className="card-title">📊 Category Breakdown</div>
          <table className="table">
            <thead>
              <tr>
                <th>Category</th>
                <th>Files</th>
                <th>Size (MB)</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(stats.categories).map(([category, data]) => (
                <tr key={category}>
                  <td>{category}</td>
                  <td>{data.files}</td>
                  <td>{(data.size_bytes / (1024 * 1024)).toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
