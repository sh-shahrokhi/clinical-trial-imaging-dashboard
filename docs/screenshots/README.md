# Screenshots

Drop PNGs here with these filenames so the top-level `README.md` renders them automatically:

| File | What to capture |
|------|-----------------|
| `dashboard.png` | The full Dashboard tab — enrollment chart, QC pass rate, missing scans, deviations, audit trail. Use 1280×800+ on a clean browser window. |
| `upload.png` | The Upload DICOMs tab with the form filled in and 2-3 `.dcm` files queued. Capture the result metrics if possible. |
| `swagger.png` | The FastAPI `/docs` page showing endpoint list expanded. |
| `audit-trail.png` (optional) | Close-up of the "Recent Activity" panel after a few uploads + QC runs. |

## How to capture (Windows)

1. Run the app:
   ```powershell
   uv run uvicorn app.main:app --reload --port 8000 --app-dir backend
   # in another terminal:
   cd dashboard
   $env:API_BASE_URL="http://localhost:8000"
   uv run --project .. streamlit run streamlit_app.py
   ```
2. Open http://localhost:8501 and http://localhost:8000/docs.
3. Use **Win + Shift + S** (Snipping Tool) → save as the filename above.
4. Optional: trim with [Squoosh](https://squoosh.app/) to ~300 KB before committing.

## Optional GIF

A 10–15 second screencast of an upload → QC update cycle is the single
highest-impact addition. Use [ScreenToGif](https://www.screentogif.com/) or
[LICEcap](https://www.cockos.com/licecap/), save as `demo.gif` here, and the
README will embed it.
