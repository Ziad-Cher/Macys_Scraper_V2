# 🛍️ Macy's Scraper Manager 2.0

> A complete **Web UI** for managing Macy's product scraping with real-time monitoring, batch processing, and intelligent resume functionality.

## ✨ Features

### 🎯 Core Scraping
- ✅ **Batch Processing** - Process products in configurable batch sizes
- ✅ **Headless Mode** - Run browser automation invisibly (default)
- ✅ **URL Tracking** - Track processed and failed URLs per category
- ✅ **Resume Failed** - Re-scrape only failed URLs intelligently
- ✅ **Multiple Categories** - Support for skincare, fragrance, makeup, etc.

### 🌐 Web UI Features
- 📊 **Real-time Dashboard** - Live status, statistics, and progress
- 🎮 **Scraper Controls** - Start, stop, and resume operations
- 📁 **File Manager** - Preview, download, and delete CSV files
- 📋 **Log Viewer** - Real-time log streaming via WebSocket
- ⚙️ **Settings Panel** - Configure batch size, delays, headless mode
- 🔄 **Auto-refresh** - Real-time updates via WebSocket

### 💾 Data Management
- Category-specific file organization
- `{category}_products.csv` - Scraped product data
- `{category}_processed_urls.csv` - Successfully processed URLs
- `{category}_failed_urls.csv` - Failed URLs (for resume)
- CSV preview with 10-row limit
- One-click download and delete

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│              React Frontend (Port 5173)                  │
│  Dashboard | Controls | Files | Logs | Settings        │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP + WebSocket
┌────────────────────▼────────────────────────────────────┐
│             FastAPI Backend (Port 8000)                  │
│  Scraper | Files | Config Routes                        │
│              WebSocket Manager                           │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│           Python Scraper (Async)                        │
│  Pipeline | Batch Processor | Browser Manager           │
└─────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.12 with venv
- Node.js 16+ and npm
- Windows/Linux/Mac

### Installation

```bash
# 1. Activate Python virtual environment
.\\venv\\Scripts\\activate              # Windows
source venv/bin/activate               # Linux/Mac

# 2. Backend dependencies (already installed)
pip install -r requirements.txt

# 3. Frontend dependencies
cd frontend && npm install && cd ..
```

### Launch Application

**Option 1: Using batch/shell scripts (Recommended)**

```bash
# Terminal 1 - Backend
.\\run_server.bat                       # Windows
bash run_server.sh                      # Linux/Mac

# Terminal 2 - Frontend (after backend starts)
.\\run_frontend.bat                     # Windows
bash run_frontend.sh                    # Linux/Mac
```

**Option 2: Direct Python launch**

```bash
python run_server.py
```

### Access Application

- **Web UI:** http://localhost:5173
- **API Docs:** http://localhost:8000/docs
- **Backend:** http://localhost:8000
- **WebSocket:** ws://localhost:8000/ws/logs

---

## 📖 Usage Guide

### Dashboard
- View current scraper status
- Monitor statistics in real-time
- See category breakdowns

### Scraper Controls
1. Select a category (skincare, fragrance, makeup)
2. Choose mode:
   - **Products Only** - Scrape product listings
   - **Reviews Only** - Scrape reviews
   - **Both** - Scrape both
   - **Resume Failed** - Re-scrape failed URLs
3. Set batch size (1-100 products per batch)
4. Click "Start Scraping" and monitor progress

### File Manager
- Browse all generated CSV files
- Preview first 10 rows
- Download files
- Delete files to free space
- View file statistics

### Logs
- Real-time log stream from backend
- Filter by log level (Info, Warning, Error, Debug)
- Auto-scroll to latest entries
- Clear log history

### Settings
- **Headless Mode** - Run browser invisibly (default: enabled)
- **Batch Size** - Products per batch (default: 10)
- **Delays** - Random delays between requests (1-3s default)
- **Max Concurrent Categories** - Parallel processing limit

---

## 📁 Project Structure

```
Macys_Scraper/
├── api/                          # ← FastAPI Backend
│   ├── app.py                    # Main FastAPI app
│   ├── models.py                 # Pydantic models
│   ├── websocket_manager.py      # WebSocket handler
│   └── routes/
│       ├── scraper.py            # Scraper endpoints
│       ├── files.py              # File management
│       └── config.py             # Configuration
│
├── frontend/                     # ← React Frontend
│   ├── package.json
│   ├── vite.config.js
│   ├── public/index.html
│   └── src/
│       ├── components/           # React components
│       │   ├── Dashboard.jsx
│       │   ├── ScraperControls.jsx
│       │   ├── FileManager.jsx
│       │   ├── LogViewer.jsx
│       │   └── Settings.jsx
│       └── services/             # API & WebSocket clients
│           ├── api.js
│           └── websocket.js
│
├── scraper/                      # ← Python Scraper (existing)
│   ├── pipeline.py
│   ├── batch_processor.py
│   ├── browser.py
│   ├── navigator.py
│   └── ...
│
├── data/output/                  # ← Generated CSV files
│   ├── skincare_products.csv
│   ├── skincare_processed_urls.csv
│   ├── skincare_failed_urls.csv
│   └── ...
│
├── run_server.bat/sh             # Backend launcher
├── run_frontend.bat/sh           # Frontend launcher
├── WEB_UI_SETUP.md               # Detailed setup guide
└── README.md                     # This file
```

---

## 🔌 API Endpoints

### Scraper Operations

```bash
# Get current status
GET /api/scraper/status

# Start scraping
POST /api/scraper/start
{
  "category": "skincare",
  "mode": "products",        # or "reviews", "both", "resume-failed"
  "batch_size": 10
}

# Stop scraping
POST /api/scraper/stop

# Get available categories
GET /api/scraper/categories
```

### File Management

```bash
# List all files
GET /api/files/list

# Preview file (first 10 rows)
GET /api/files/preview/{filename}

# Download file
GET /api/files/download/{filename}

# Delete file
DELETE /api/files/delete/{filename}

# Get statistics
GET /api/files/stats
```

### Configuration

```bash
# Get settings
GET /api/config/settings

# Update settings
PUT /api/config/settings
{
  "headless": true,
  "batch_size": 10,
  "min_delay_seconds": 1.0,
  "max_delay_seconds": 3.0,
  "max_concurrent_categories": 3
}

# Get delay settings
GET /api/config/delays

# Update delays
PUT /api/config/delays?min_delay=1.0&max_delay=3.0
```

### WebSocket (Real-time Logs)

```javascript
// Connect
const ws = new WebSocket('ws://localhost:8000/ws/logs')

// Receive log entries
ws.onmessage = (event) => {
  const log = JSON.parse(event.data)
  console.log(log)  // {timestamp, level, message, category}
}
```

---

## 🛠️ Technology Stack

### Backend
- **FastAPI** - Modern Python web framework
- **Uvicorn** - ASGI web server
- **Pydantic** - Data validation
- **python-socketio** - WebSocket support
- **Playwright** - Browser automation

### Frontend
- **React 18** - UI library
- **Vite** - Build tool (fast development)
- **Axios** - HTTP client
- **Socket.io-client** - WebSocket client
- **CSS3** - Styling (no external UI library - minimal dependencies)

### DevOps
- **Python venv** - Isolated Python environment
- **npm** - Package manager
- **Docker** - Optional containerization

---

## 📊 Example Workflow

1. **Start Application**
   ```bash
   # Terminal 1
   .\\run_server.bat
   
   # Terminal 2
   .\\run_frontend.bat
   ```

2. **Open Web UI**
   - Navigate to http://localhost:5173

3. **Start Scraping**
   - Select "skincare" category
   - Choose "Products Only" mode
   - Set batch size to 20
   - Click "Start Scraping"

4. **Monitor Progress**
   - Watch dashboard for statistics
   - View real-time logs
   - See WebSocket connection status (green = connected)

5. **Resume Failed URLs**
   - After scraping completes
   - Go to Scraper tab
   - Change mode to "Resume Failed"
   - Click "Resume Failed"

6. **Manage Files**
   - Preview CSV files in File Manager
   - Download for analysis
   - Delete old files to save space

7. **Adjust Settings**
   - Go to Settings tab
   - Change batch size, delays, etc.
   - Click "Save"

---

## 🐛 Troubleshooting

### Backend won't start

```bash
# Check if port 8000 is in use
netstat -ano | findstr :8000   # Windows
lsof -i :8000                   # Linux/Mac

# Use different port
python -m uvicorn api.app:app --port 8001
```

### Frontend won't connect to backend

- Verify backend is running: http://localhost:8000
- Check browser console (F12) for CORS errors
- Ensure WebSocket URL is correct: ws://localhost:8000/ws/logs

### npm install fails

```bash
cd frontend
npm cache clean --force
npm install --legacy-peer-deps
```

### CORS errors

- CORS is already configured in `api/app.py`
- Check that frontend is connecting to correct backend URL
- Verify no proxy interference

---

## 📚 Documentation

- [WEB_UI_SETUP.md](WEB_UI_SETUP.md) - Detailed setup and troubleshooting
- [BATCH_PROCESSING.md](BATCH_PROCESSING.md) - Batch processing guide
- [QUICK_START.md](QUICK_START.md) - CLI quick reference
- API Documentation: http://localhost:8000/docs (when running)

---

## 🔒 Security Notes

- Change API endpoints if exposing publicly
- Add authentication/authorization for production
- Use environment variables for sensitive data
- Enable HTTPS/WSS for production
- Implement rate limiting

---

## 📈 Performance

- **Concurrent Batching** - Process multiple products in parallel
- **WebSocket** - Real-time updates without polling
- **CSS-only UI** - No heavy JS framework overhead
- **Async/Await** - Non-blocking I/O operations

---

## 🚀 Future Enhancements

- [ ] User authentication & authorization
- [ ] Database for historical data
- [ ] Advanced filtering and search
- [ ] Email notifications
- [ ] Scheduling (cron jobs)
- [ ] Multiple concurrent scraping jobs
- [ ] Data visualization charts
- [ ] Export to multiple formats (JSON, Excel, etc.)

---

## 📝 License

This project is proprietary software for Macy's product scraping.

---

## 👨‍💻 Development

### Add New Feature

1. Create backend endpoint in `api/routes/`
2. Create frontend component in `frontend/src/components/`
3. Connect with API client in `frontend/src/services/api.js`
4. Test in browser DevTools

### Run Backend in Debug Mode

```bash
python run_server.py
# or
python -m uvicorn api.app:app --reload
```

### Run Frontend in Debug Mode

```bash
cd frontend
npm run dev
# HMR (Hot Module Replacement) enabled
```

---

## 🎉 Enjoy!

Your Macy's Scraper is now ready with a full-featured Web UI. Start scraping! 🚀

For questions or issues, check the [WEB_UI_SETUP.md](WEB_UI_SETUP.md) file or review the logs in the application.
