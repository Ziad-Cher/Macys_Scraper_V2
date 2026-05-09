import axios from 'axios'

const API_BASE_URL = '/api'

const client = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const scraperAPI = {
  // Status endpoints
  getStatus: () => client.get('/scraper/status'),
  
  // Control endpoints
  startScraping: (category, mode = 'products', batchSize = 10) =>
    client.post('/scraper/start', { category, mode, batch_size: batchSize }),
  
  stopScraping: () => client.post('/scraper/stop'),
  
  resumeFailed: (category, batchSize = 10) =>
    client.post('/scraper/resume-failed', { category, mode: 'resume-failed', batch_size: batchSize }),
  
  getCategories: () => client.get('/scraper/categories'),
}

export const filesAPI = {
  // File management
  listFiles: () => client.get('/files/list'),
  
  previewFile: (filename) => client.get(`/files/preview/${filename}`),
  
  downloadFile: (filename) => {
    window.open(`${API_BASE_URL}/files/download/${filename}`)
  },
  
  deleteFile: (filename) => client.delete(`/files/delete/${filename}`),
  
  getStatistics: () => client.get('/files/stats'),
}

export const configAPI = {
  // Configuration
  getSettings: () => client.get('/config/settings'),
  
  updateSettings: (settings) => client.put('/config/settings', settings),
  
  getDelays: () => client.get('/config/delays'),
  
  updateDelays: (minDelay, maxDelay) =>
    client.put('/config/delays', null, {
      params: { min_delay: minDelay, max_delay: maxDelay },
    }),
}

export default client
