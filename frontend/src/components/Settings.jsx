import React, { useState, useEffect } from 'react'
import { configAPI } from '../services/api'

export default function Settings() {
  const [settings, setSettings] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [delays, setDelays] = useState(null)

  useEffect(() => {
    fetchSettings()
  }, [])

  const fetchSettings = async () => {
    try {
      setLoading(true)
      const [settingsRes, delaysRes] = await Promise.all([
        configAPI.getSettings(),
        configAPI.getDelays(),
      ])
      setSettings(settingsRes.data)
      setDelays(delaysRes.data)
    } catch (error) {
      console.error('Error fetching settings:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleSettingsChange = (key, value) => {
    setSettings({ ...settings, [key]: value })
  }

  const handleDelaysChange = (key, value) => {
    setDelays({ ...delays, [key]: value })
  }

  const handleSaveSettings = async () => {
    try {
      setSaving(true)
      await configAPI.updateSettings(settings)
      alert('Settings saved successfully')
    } catch (error) {
      console.error('Error saving settings:', error)
      alert('Error saving settings')
    } finally {
      setSaving(false)
    }
  }

  const handleSaveDelays = async () => {
    try {
      setSaving(true)
      await configAPI.updateDelays(delays.min_delay_seconds, delays.max_delay_seconds)
      alert('Delays saved successfully')
    } catch (error) {
      console.error('Error saving delays:', error)
      alert('Error saving delays')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <div className="card">Loading...</div>

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
      {/* Scraper Settings */}
      <div className="card">
        <div className="card-title">⚙️ Scraper Settings</div>

        <div className="form-group">
          <label>Headless Mode</label>
          <select
            value={settings?.headless ? 'true' : 'false'}
            onChange={(e) => handleSettingsChange('headless', e.target.value === 'true')}
          >
            <option value="true">Enabled</option>
            <option value="false">Disabled</option>
          </select>
        </div>

        <div className="form-group">
          <label>Batch Size</label>
          <input
            type="number"
            value={settings?.batch_size || 10}
            onChange={(e) => handleSettingsChange('batch_size', parseInt(e.target.value) || 1)}
            min="1"
            max="100"
          />
        </div>

        <div className="form-group">
          <label>Max Concurrent Categories</label>
          <input
            type="number"
            value={settings?.max_concurrent_categories || 3}
            onChange={(e) => handleSettingsChange('max_concurrent_categories', parseInt(e.target.value) || 1)}
            min="1"
            max="10"
          />
        </div>

        <button className="btn btn-primary" onClick={handleSaveSettings} disabled={saving}>
          💾 Save Settings
        </button>
      </div>

      {/* Delay Settings */}
      <div className="card">
        <div className="card-title">⏱️ Delay Settings</div>

        <div className="form-group">
          <label>Minimum Delay (seconds)</label>
          <input
            type="number"
            value={delays?.min_delay_seconds || 1}
            onChange={(e) => handleDelaysChange('min_delay_seconds', parseFloat(e.target.value) || 0)}
            min="0"
            step="0.5"
          />
        </div>

        <div className="form-group">
          <label>Maximum Delay (seconds)</label>
          <input
            type="number"
            value={delays?.max_delay_seconds || 3}
            onChange={(e) => handleDelaysChange('max_delay_seconds', parseFloat(e.target.value) || 0)}
            min="0"
            step="0.5"
          />
        </div>

        <button className="btn btn-primary" onClick={handleSaveDelays} disabled={saving}>
          💾 Save Delays
        </button>
      </div>
    </div>
  )
}
