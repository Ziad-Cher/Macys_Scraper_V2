import React, { useState, useEffect } from 'react'
import { filesAPI } from '../services/api'

export default function FileManager() {
  const [files, setFiles] = useState([])
  const [preview, setPreview] = useState(null)
  const [selectedFile, setSelectedFile] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchFiles()
  }, [])

  const fetchFiles = async () => {
    try {
      setLoading(true)
      const res = await filesAPI.listFiles()
      setFiles(res.data.files)
    } catch (error) {
      console.error('Error fetching files:', error)
    } finally {
      setLoading(false)
    }
  }

  const handlePreview = async (filename) => {
    try {
      setSelectedFile(filename)
      const res = await filesAPI.previewFile(filename)
      setPreview(res.data)
    } catch (error) {
      console.error('Error previewing file:', error)
      alert('Error previewing file')
    }
  }

  const handleDownload = (filename) => {
    filesAPI.downloadFile(filename)
  }

  const handleDelete = async (filename) => {
    if (!confirm(`Are you sure you want to delete ${filename}?`)) return

    try {
      await filesAPI.deleteFile(filename)
      alert('File deleted successfully')
      fetchFiles()
    } catch (error) {
      console.error('Error deleting file:', error)
      alert('Error deleting file')
    }
  }

  if (loading) return <div className="card">Loading...</div>

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', height: '100%' }}>
      {/* File List */}
      <div className="card" style={{ overflowY: 'auto' }}>
        <div className="card-title">📁 CSV Files</div>
        {files.length === 0 ? (
          <p className="text-muted">No files found</p>
        ) : (
          <table className="table" style={{ fontSize: '0.8rem' }}>
            <thead>
              <tr>
                <th>Filename</th>
                <th>Type</th>
                <th>Rows</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {files.map((file) => (
                <tr key={file.filename}>
                  <td title={file.filename} style={{ maxWidth: '200px', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {file.filename}
                  </td>
                  <td>
                    <span className="badge badge-info">{file.file_type}</span>
                  </td>
                  <td>{file.rows}</td>
                  <td>
                    <div className="btn-group" style={{ gap: '0.25rem' }}>
                      <button
                        className="btn btn-secondary"
                        onClick={() => handlePreview(file.filename)}
                        style={{ padding: '0.375rem 0.75rem', fontSize: '0.75rem' }}
                      >
                        👁️
                      </button>
                      <button
                        className="btn btn-secondary"
                        onClick={() => handleDownload(file.filename)}
                        style={{ padding: '0.375rem 0.75rem', fontSize: '0.75rem' }}
                      >
                        ⬇️
                      </button>
                      <button
                        className="btn btn-danger"
                        onClick={() => handleDelete(file.filename)}
                        style={{ padding: '0.375rem 0.75rem', fontSize: '0.75rem' }}
                      >
                        🗑️
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Preview */}
      <div className="card" style={{ overflowY: 'auto' }}>
        <div className="card-title">👁️ Preview</div>
        {!selectedFile ? (
          <p className="text-muted">Select a file to preview</p>
        ) : !preview ? (
          <p className="text-muted">Loading...</p>
        ) : (
          <>
            <p className="text-muted" style={{ fontSize: '0.875rem' }}>
              {preview.filename} ({preview.total_rows} rows)
            </p>
            <table className="table" style={{ fontSize: '0.75rem' }}>
              <thead>
                <tr>
                  {preview.headers.map((header) => (
                    <th key={header}>{header}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {preview.preview_rows.map((row, idx) => (
                  <tr key={idx}>
                    {preview.headers.map((header) => (
                      <td key={header}>{row[header] || '-'}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}
      </div>
    </div>
  )
}
