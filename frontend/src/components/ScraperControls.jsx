import React, { useState, useEffect } from 'react'
import { scraperAPI } from '../services/api'

export default function ScraperControls() {
  const [selectedCategory, setSelectedCategory] = useState('')
  const [categories, setCategories] = useState([])
  const [mode, setMode] = useState('products')
  const [batchSize, setBatchSize] = useState(10)
  const [isRunning, setIsRunning] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    const fetchCategories = async () => {
      try {
        console.log('Fetching categories from API...')
        const res = await scraperAPI.getCategories()
        console.log('API Response:', res.data)
        
        const cats = res.data.categories || []
        console.log('Categories loaded:', cats)
        
        setCategories(cats)
        if (cats.length > 0) {
          setSelectedCategory(cats[0])
        } else {
          setError('No categories available. Please check the backend.')
        }
      } catch (err) {
        console.error('Error fetching categories:', err)
        setError(`Failed to load categories: ${err.message}`)
      } finally {
        setLoading(false)
      }
    }

    fetchCategories()
  }, [])

  const handleStart = async () => {
    try {
      setIsRunning(true)
      console.log(`Starting ${mode} scraping for ${selectedCategory}`)
      await scraperAPI.startScraping(selectedCategory, mode, batchSize)
      alert(`Started ${mode} scraping for ${selectedCategory}`)
    } catch (error) {
      console.error('Error starting scraper:', error)
      alert('Error starting scraper: ' + error.message)
    } finally {
      setIsRunning(false)
    }
  }

  const handleStop = async () => {
    try {
      await scraperAPI.stopScraping()
      setIsRunning(false)
      alert('Scraper stopped')
    } catch (error) {
      console.error('Error stopping scraper:', error)
      alert('Error stopping scraper: ' + error.message)
    }
  }

  const handleResumeFailed = async () => {
    try {
      setIsRunning(true)
      console.log(`Starting resume-failed for ${selectedCategory}`)
      await scraperAPI.resumeFailed(selectedCategory, batchSize)
      alert(`Started resume-failed for ${selectedCategory}`)
    } catch (error) {
      console.error('Error resuming failed:', error)
      alert('Error resuming failed URLs: ' + error.message)
    } finally {
      setIsRunning(false)
    }
  }

  if (loading) return <div className="card">Loading categories...</div>

  if (error) {
    return <div className="card" style={{ color: '#ff6b6b' }}>⚠️ {error}</div>
  }

  if (categories.length === 0) {
    return <div className="card" style={{ color: '#ff6b6b' }}>❌ No categories available</div>
  }

  return (
    <div className="content-area">
      <div className="card">
        <div className="card-title">⚙️ Scraper Controls</div>

        <div className="form-group">
          <label>Select Category</label>
          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            disabled={isRunning}
          >
            {categories.map((cat) => (
              <option key={cat} value={cat}>
                {cat.charAt(0).toUpperCase() + cat.slice(1)}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label>Scraping Mode</label>
          <select value={mode} onChange={(e) => setMode(e.target.value)} disabled={isRunning}>
            <option value="products">Products Only</option>
            <option value="reviews">Reviews Only</option>
            <option value="both">Both (Products & Reviews)</option>
            <option value="resume-failed">Resume Failed URLs</option>
          </select>
        </div>

        <div className="form-group">
          <label>Batch Size</label>
          <input
            type="number"
            value={batchSize}
            onChange={(e) => setBatchSize(Math.max(1, parseInt(e.target.value) || 1))}
            disabled={isRunning}
            min="1"
            max="100"
          />
        </div>

        <div className="btn-group">
          <button
            className="btn btn-success"
            onClick={handleStart}
            disabled={isRunning}
          >
            ▶️ Start Scraping
          </button>
          <button
            className="btn btn-warning"
            onClick={handleResumeFailed}
            disabled={isRunning}
          >
            ↻ Resume Failed
          </button>
          <button
            className="btn btn-danger"
            onClick={handleStop}
            disabled={!isRunning}
          >
            ⏹️ Stop
          </button>
        </div>

        {isRunning && (
          <div style={{ marginTop: '1rem', padding: '1rem', backgroundColor: 'rgba(16, 185, 129, 0.1)', borderRadius: '6px' }}>
            <span style={{ color: 'var(--color-success)' }}>🟢 Scraper is running...</span>
          </div>
        )}
      </div>
    </div>
  )
}
