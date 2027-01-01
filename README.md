# StreamFetch

A small video information and download web app built with **HTML, CSS, JavaScript, FastAPI and yt-dlp**.

> Use this project only for videos you own or have permission to download. Respect copyright, platform terms, and applicable laws. This project does not bypass DRM or access controls and is not affiliated with YouTube.

## Features

- YouTube URL validation on the backend
- Video title, thumbnail, uploader and duration preview
- Selectable maximum resolution (up to 2160p, when available)
- Download response handled by the browser
- Responsive, dependency-free frontend
- FastAPI health endpoint and interactive API docs

## Project structure

```text
StreamFetch/
├── backend/
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── css/style.css
│   └── js/app.js
├── .gitignore
└── README.md
```

## Run locally

### 1. Start the API

```bash
cd backend
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

macOS/Linux:

```bash
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

API: `http://127.0.0.1:8000`  
Swagger docs: `http://127.0.0.1:8000/docs`

### 2. Open the frontend

Open `frontend/index.html` in your browser while the API is running.

If your browser blocks requests from a local file, serve the frontend instead:

```bash
cd frontend
python -m http.server 5500
```

Then visit `http://127.0.0.1:5500`.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | API status |
| GET | `/api/health` | Health check |
| POST | `/api/info` | Read video metadata |
| POST | `/api/download` | Download permitted video |

Example request body:

```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "quality": 720
}
```

## Deployment notes

- Deploy the `backend` folder as a Python web service (for example, on Render).
- Set `FRONTEND_ORIGIN` to the exact deployed frontend origin, such as `https://yourname.github.io`.
- Update `API_BASE` at the top of `frontend/js/app.js` to your deployed API URL.
- Publish the `frontend` folder with GitHub Pages.

The free hosting tiers of some providers may sleep or impose bandwidth/time limits. Large video downloads may exceed those limits. For production use, add authentication, rate limiting, download size limits, job management and storage controls.

## License

MIT — see `LICENSE`.
