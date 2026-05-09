# Macy's Scraper Web UI Setup Guide

## 🚀 Overview

The Macy's Scraper now includes a complete Web UI built with **FastAPI** (backend) and **React** (frontend) that allows you to manage scraping operations with real-time logging, file management, and configuration controls.

**Key Features:**
- ✅ Real-time status monitoring with WebSocket logs
- ✅ Start/Stop/Resume scraping with batch processing
- ✅ CSV file management (preview, download, delete)
- ✅ Configuration panel for settings adjustment
- ✅ Global and per-category statistics dashboard
- ✅ Category-specific failed URL tracking

---

## 📋 Prerequisites

### Required Tools
1. **Python 3.12** with virtual environment (venv)
2. **Node.js 16+** and **npm** (for React frontend)
3. **Git** (optional, for cloning/versioning)

### Python Dependencies (Already Installed in venv)
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `python-socketio` - WebSocket support
- `pydantic` - Data validation
- `aiofiles` - Async file operations

### Node.js Dependencies (Auto-installed)
- `react` - UI framework
- `axios` - HTTP client
- `socket.io-client` - WebSocket client

---

## 🛠️ Installation & Setup

### Step 1: Verify Python Virtual Environment

```bash
# Windows
.\\venv\\Scripts\\activate

# Linux/Mac
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt.

### Step 2: Verify Backend Dependencies

```bash
# Check if FastAPI is installed
pip list | grep fastapi

# If not installed, run:
pip install fastapi uvicorn python-socketio python-multipart aiofiles pydantic pydantic-settings python-dotenv
```

### Step 3: Verify/Install Node.js

```bash
# Check if Node.js is installed
node --version
npm --version

# If not installed, download from https://nodejs.org/ (LTS version)
```

### Step 4: Install Frontend Dependencies

```bash
cd frontend
npm install
```

This creates a `node_modules/` directory with all React dependencies.

---

## 🚀 Running the Application

### Option 1: Terminal-based Launch (Easiest)

**Windows (PowerShell):**
```powershell
# Terminal 1 - Backend
.\\run_server.bat

# Terminal 2 - Frontend (after backend starts)
.\\run_frontend.bat
```

**Linux/Mac:**
```bash
# Terminal 1 - Backend
bash run_server.sh

# Terminal 2 - Frontend (after backend starts)
bash run_frontend.sh
```

### Option 2: Python-based Launch

```bash
# Activate venv first
.\\venv\\Scripts\\activate  # Windows
source venv/bin/activate    # Linux/Mac

# Run backend
python run_server.py
```

---

## 📱 Accessing the Application

Once both backend and frontend are running:

### **Frontend (React UI)**
- **URL:** http://localhost:5173
- **Features:**
  - Dashboard with live statistics
  - Scraper controls (Start/Stop/Resume)
  - File manager with preview/download
  - Real-time log viewer
  - Settings panel

### **Backend (FastAPI API)**
- **URL:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs (Swagger UI)
- **WebSocket:** ws://localhost:8000/ws/logs (for real-time logs)

### **API Endpoints**

**Scraper Control:**
```
GET  /api/scraper/status          # Get scraper status
POST /api/scraper/start           # Start scraping
POST /api/scraper/stop            # Stop scraping
POST /api/scraper/resume-failed   # Resume failed URLs
GET  /api/scraper/categories      # List available categories
```

**File Management:**
```
GET    /api/files/list                    # List all CSV files
GET    /api/files/preview/{filename}      # Preview file contents
GET    /api/files/download/{filename}     # Download file
DELETE /api/files/delete/{filename}       # Delete file
GET    /api/files/stats                   # Get file statistics
```

**Configuration:**
```
GET /api/config/settings      # Get current settings
PUT /api/config/settings      # Update settings
GET /api/config/delays        # Get delay settings
PUT /api/config/delays        # Update delays
```

**Real-time Logs:**
```
WS /ws/logs   # WebSocket for real-time log streaming
```

---

## 🎯 Using the Web UI

### Dashboard Tab
- **View:** Overall status, statistics, and file summaries
- **Auto-refresh:** Updates every 2 seconds
- **Shows:**
  - Current scraper status (running/idle)
  - Products found and URLs processed
  - Total files and storage space
  - Per-category breakdown

### Scraper Tab
- **Select Category:** Choose which category to scrape
- **Select Mode:**
  - `Products Only` - Scrape product listings
  - `Reviews Only` - Scrape product reviews
  - `Both` - Scrape products and reviews
  - `Resume Failed` - Re-scrape failed URLs from CSV
- **Batch Size:** Number of products per batch (1-100)
- **Actions:**
  - ▶️ Start Scraping
  - ↻ Resume Failed
  - ⏹️ Stop (when running)

### Files Tab
- **Left Panel:** List of all CSV files
  - Shows filename, type, row count
  - 👁️ Preview button
  - ⬇️ Download button
  - 🗑️ Delete button
- **Right Panel:** File preview
  - First 10 rows of selected file
  - Column headers and values
  - Total row count

### Logs Tab
- **Real-time Display:** Live log stream from backend
- **Filtering:** Filter by log level (All, Info, Warning, Error, Debug)
- **Auto-scroll:** Automatically scrolls to latest entry
- **Clear:** Button to clear log history

### Settings Tab
- **Scraper Settings:**
  - Headless Mode (True/False)
  - Batch Size (1-100)
  - Max Concurrent Categories (1-10)
- **Delay Settings:**
  - Minimum Delay (seconds)
  - Maximum Delay (seconds)
- **Save:** Persist settings to backend

---

## 📊 File Organization

Generated files are stored in `data/output/`:

```
data/output/
├── skincare_products.csv           # Products for skincare category
├── skincare_processed_urls.csv     # Successfully scraped URLs
├── skincare_failed_urls.csv        # Failed URLs (can resume)
├── fragrance_products.csv
├── fragrance_processed_urls.csv
├── fragrance_failed_urls.csv
├── makeup_products.csv
└── makeup_processed_urls.csv
```

**File Types:**
- `*_products.csv` - Scraped product data
- `*_processed_urls.csv` - URLs already scraped (prevents duplicates)
- `*_failed_urls.csv` - URLs that failed (can resume with "Resume Failed" mode)

---

## 🔍 Troubleshooting

### Backend Won't Start

```bash
# Check if port 8000 is in use
# Windows:
netstat -ano | findstr :8000

# Linux/Mac:
lsof -i :8000

# Kill the process and try again
# Or use a different port:
python -m uvicorn api.app:app --port 8001
```

### Frontend Won't Connect to Backend

1. Ensure backend is running: http://localhost:8000
2. Check browser console (F12) for errors
3. Verify CORS settings in `api/app.py`
4. Try disabling browser extensions/cache

### WebSocket Connection Failed

- Ensure WebSocket is not blocked by firewall
- Check proxy settings if behind corporate network
- Try connecting with `ws://localhost:8000/ws/logs` directly

### npm install Fails

```bash
cd frontend

# Clear npm cache
npm cache clean --force

# Try install again
npm install

# If still fails, try with legacy deps:
npm install --legacy-peer-deps
```

---

## 📝 Project Structure

```
Macys_Scraper/
├── api/
│   ├── __init__.py
│   ├── app.py                  # Main FastAPI app
│   ├── models.py               # Pydantic models
│   ├── websocket_manager.py    # WebSocket handler
│   └── routes/
│       ├── scraper.py          # Scraper endpoints
│       ├── files.py            # File management endpoints
│       └── config.py           # Configuration endpoints
│
├── frontend/
│   ├── package.json            # NPM dependencies
│   ├── vite.config.js          # Vite build config
│   ├── public/
│   │   └── index.html          # HTML template
│   └── src/
│       ├── main.jsx            # React entry point
│       ├── App.jsx             # Main app component
│       ├── App.css             # Styles
│       ├── components/
│       │   ├── Dashboard.jsx
│       │   ├── ScraperControls.jsx
│       │   ├── FileManager.jsx
│       │   ├── LogViewer.jsx
│       │   └── Settings.jsx
│       └── services/
│           ├── api.js          # API client
│           └── websocket.js    # WebSocket client
│
├── run_server.bat              # Backend launch (Windows)
├── run_server.sh               # Backend launch (Linux/Mac)
├── run_frontend.bat            # Frontend launch (Windows)
├── run_frontend.sh             # Frontend launch (Linux/Mac)
└── ... (existing scraper files)
```

---

## 🌐 Deployment

### Production Build

**Frontend:**
```bash
cd frontend
npm run build
# Generates dist/ folder with optimized production build
```

**Backend:**
```bash
# Use gunicorn for production (install: pip install gunicorn)
gunicorn api.app:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Docker (Optional)

Create `Dockerfile`:
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["python", "-m", "uvicorn", "api.app:app", "--host", "0.0.0.0"]
```

Build and run:
```bash
docker build -t macys-scraper .
docker run -p 8000:8000 macys-scraper
```

---

## 📞 Support & Issues

- **API Documentation:** http://localhost:8000/docs
- **WebSocket Testing:** Use browser DevTools → Console
- **Logs:** Check terminal output for error messages
- **Python Logs:** Check `scraper.log` file

---

## 🎉 Next Steps

1. ✅ Start the backend: `run_server.bat` or `bash run_server.sh`
2. ✅ Start the frontend: `run_frontend.bat` or `bash run_frontend.sh`
3. ✅ Open http://localhost:5173 in browser
4. ✅ Select category and start scraping!

Enjoy! 🚀
