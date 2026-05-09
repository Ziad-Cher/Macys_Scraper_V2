# ⚡ Quick Start - Web UI

## Get Running in 3 Minutes ⏱️

### Prerequisites
- ✅ Python 3.12 (with venv already created)
- ✅ Node.js installed
- ✅ You're in the Macys_Scraper directory

---

## Step 1: Activate Python Virtual Environment

**Windows (PowerShell):**
```powershell
.\\venv\\Scripts\\activate
```

**Linux/Mac (Bash):**
```bash
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt.

---

## Step 2: Install Frontend Dependencies

```bash
cd frontend
npm install
cd ..
```

This takes ~30 seconds on first run.

---

## Step 3: Start Backend (Terminal 1)

**Windows:**
```bash
.\\run_server.bat
```

**Linux/Mac:**
```bash
bash run_server.sh
```

You should see:
```
🚀 Uvicorn running on http://0.0.0.0:8000
```

✅ Backend is ready!

---

## Step 4: Start Frontend (Terminal 2 - New Terminal)

Make sure venv is still activated, then:

**Windows:**
```bash
.\\run_frontend.bat
```

**Linux/Mac:**
```bash
bash run_frontend.sh
```

You should see:
```
VITE v5.x.x ready in xxx ms
➜ Local: http://localhost:5173/
```

✅ Frontend is ready!

---

## Step 5: Open in Browser

```
http://localhost:5173
```

You should see the **Macy's Scraper Manager** dashboard 🎉

---

## First Scrape

1. **Dashboard Tab** - View current status
2. **Scraper Tab** - Select a category (e.g., "skincare")
3. **Click "▶️ Start Scraping"**
4. **Watch the logs** - Real-time updates in "Logs" tab
5. **Check files** - View results in "Files" tab

---

## URL Reference

| URL | Purpose |
|-----|---------|
| http://localhost:5173 | 🎨 Web UI (React) |
| http://localhost:8000 | 🔌 API Backend |
| http://localhost:8000/docs | 📖 API Documentation |
| ws://localhost:8000/ws/logs | 📡 WebSocket (Logs) |

---

## Common Operations

### Stop Scraping
- Click **⏹️ Stop** button in Scraper tab

### Resume Failed URLs
1. Go to **Scraper** tab
2. Change mode to **"Resume Failed"**
3. Click **↻ Resume Failed** button

### Download CSV
1. Go to **Files** tab
2. Click **⬇️** next to any file
3. File downloads to your computer

### Preview File
1. Go to **Files** tab
2. Click **👁️** to see first 10 rows

### Change Settings
1. Go to **Settings** tab
2. Adjust values (batch size, delays, etc.)
3. Click **💾 Save**

---

## Troubleshooting

### Port Already in Use
```bash
# Kill process using port 8000 (Windows)
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Or use different port in run_server.bat:
# Change to: python -m uvicorn api.app:app --port 8001
```

### npm install Fails
```bash
cd frontend
npm cache clean --force
npm install --legacy-peer-deps
```

### WebSocket Connection Failed
- Check that backend is running (`http://localhost:8000` accessible)
- Check browser console (F12) for errors
- Try refreshing page

### Import Errors in Backend
- Make sure venv is activated
- Run `pip install -r requirements.txt`

---

## File Locations

- **Backend Code:** `api/`
- **Frontend Code:** `frontend/src/`
- **Output CSV Files:** `data/output/`
- **Logs:** `scraper.log` (or check Web UI Logs tab)

---

## Performance Tips

1. **Set batch size to 20-50** for faster scraping
2. **Enable headless mode** (default) for speed
3. **Adjust delays** in Settings (1-2 seconds usually enough)
4. **Close browser tabs** to free up memory

---

## Next Steps

- Read [WEB_UI_SETUP.md](WEB_UI_SETUP.md) for detailed guide
- Check [README_WEB_UI.md](README_WEB_UI.md) for features
- Review [API docs](http://localhost:8000/docs) for endpoints

---

## Support

**Issues?** Check the logs:
- **Web UI Logs Tab** - Real-time application logs
- **Browser Console** (F12) - Frontend errors
- **Terminal** - Backend output

---

**Happy scraping! 🚀**
