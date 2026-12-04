# ECO_SORT_AI
**AI-Powered Waste Classification and Smart Waste Management System**

Upload a photo of a waste item; a MobileNetV2 model predicts its category, and the site explains how to dispose of it.

> **The trained model is not included.** Train it with `training/train_model.ipynb` and copy it into `models/`.
> Until then every page works, but prediction returns a clear "model unavailable" error. No result is ever faked.

## Features
- Drag-and-drop or browse upload (JPG/JPEG/PNG, 5 MB) with preview and progress
- Predicted category, confidence, top three, low-confidence warning, disposal and recycling guidance
- Nine category guides: Plastic, Paper, Cardboard, Glass, Metal, Organic Waste, E-Waste, Textile, General Waste
- History with thumbnails, category filter, date sorting, details and delete
- Analytics computed from the database (Chart.js, bundled locally)

## Technology stack
HTML, CSS, JavaScript, Chart.js · Python, FastAPI, Uvicorn · SQLite, SQLAlchemy · TensorFlow/Keras, MobileNetV2 · Google Colab

## Folder structure
```
ECO_SORT_AI/
├── backend/app/
│   ├── main.py, prediction.py, database.py, models.py
│   ├── config.py, responses.py, category_data.py
│   └── routes/  __init__.py, predict.py, history.py, analytics.py, categories.py
├── frontend/    index, upload, result, categories, history, analytics (.html)
│   ├── css/style.css
│   ├── js/      main.js, upload.js, result.js, history.js, analytics.js
│   └── assets/  logo.svg, chart.umd.min.js (+ licence)
├── models/      your trained model goes here
├── training/    train_model.ipynb, evaluate_model.py, README.md
├── tests/       test_api.py
├── uploads/     saved images
├── .vscode/launch.json
└── requirements.txt, requirements-dev.txt, pytest.ini, README.md
```
`ecosort.db` is created in the project root on first start.

## Dataset requirements
Images arranged in folders named by label, ideally several hundred or more per category.
Categories with fewer than 50 usable images are reported as missing and left out of the model.
See [training/README.md](training/README.md) for datasets and label mapping.

## Setup on Windows 11 (PowerShell)
Install **64-bit Python 3.12** (recommended for TensorFlow compatibility) and VS Code, then open the `ECO_SORT_AI` folder.

```powershell
cd path\to\ECO_SORT_AI
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Train and place the model
1. Follow [training/README.md](training/README.md).
2. ```powershell
   Expand-Archive -Path "$HOME\Downloads\eco_sort_model.zip" -DestinationPath .\models -Force
   Get-Content .\models\model_info.json
   ```
3. Install the same versions shown in that file: `pip install tensorflow==X.Y.Z keras==A.B.C`
4. Restart the backend.

## Run
From the project root:
```powershell
python -m uvicorn backend.app.main:app --reload
```
| What | Address |
|---|---|
| Website | <http://127.0.0.1:8000> |
| Interactive API docs | <http://127.0.0.1:8000/docs> |
| Health check | <http://127.0.0.1:8000/api/health> |

Open the site through this address, not by double-clicking the HTML files. VS Code Live Server on port 5500 also works while the backend is running.

## API
All responses use `{"success", "message", "data", "error"}`.

| Method | Endpoint | Purpose | Status codes |
|---|---|---|---|
| GET | `/api/health` | Database and model status | 200 |
| POST | `/api/predict` | Form field `file` | 201, 400, 413, 415, 422, 500, 503 |
| GET | `/api/history?category=&sort=newest\|oldest&page=1&page_size=12` | List | 200, 422 |
| GET | `/api/history/{prediction_id}` | Details and guidance | 200, 404 |
| DELETE | `/api/history/{prediction_id}` | Delete record and image | 200, 404 |
| GET | `/api/categories` | Nine category guides | 200 |
| GET | `/api/analytics/summary` | Totals | 200 |
| GET | `/api/analytics/distribution` | Per category and recyclability | 200 |
| GET | `/api/analytics/daily?days=14&tz_offset=330` | Daily activity | 200 |

```powershell
curl.exe -F "file=@C:\path\photo.jpg" http://127.0.0.1:8000/api/predict
```

## Configuration (optional environment variables)
`ECOSORT_MODEL_PATH`, `ECOSORT_CLASS_NAMES_PATH`, `ECOSORT_UPLOAD_DIR`, `ECOSORT_DATABASE_URL`, `ECOSORT_MAX_UPLOAD_MB`, `ECOSORT_CORS_ORIGINS`
```powershell
$env:ECOSORT_MAX_UPLOAD_MB = "8"
```

## Security and limits
- File content is verified and decoded, not trusted by extension; size and pixel limits apply.
- Images are re-encoded under random names, which removes metadata. API responses contain no disk paths.
- Database access goes through SQLAlchemy parameterised queries.
- There is **no login**: anyone who can reach the server can view and delete history. The `users` table is reserved for adding accounts. Keep it on your own computer unless you add authentication and rate limiting.
- The model always picks one of its categories, even for a photo that is not waste.
- "Recyclable" in analytics includes composting and special collection; only General Waste is non-recyclable.

## Tests
```powershell
pip install -r requirements-dev.txt
python -m pytest
```
Tests use temporary folders and a throwaway untrained network, so your data and `models/` are untouched.

## Troubleshooting
| Problem | Fix |
|---|---|
| `Activate.ps1 cannot be loaded` | Run the `Set-ExecutionPolicy -Scope Process` line above |
| No matching TensorFlow distribution | Use 64-bit Python 3.12 |
| TensorFlow DLL load failed | Install the latest Microsoft Visual C++ Redistributable (x64) |
| pip fails with a long path error | Enable Windows long paths, or move the project closer to `C:\` |
| "waste_classifier.keras was not found" | Copy both model files into `models/` |
| "The model could not be loaded" | Install the TensorFlow and Keras versions from `model_info.json`; read the server log |
| `No module named backend` | Run uvicorn from the project root |
| Port 8000 in use | Add `--port 8001` |
| "Cannot reach the server" | Start the backend and open the site from its address |
| Slow first start | TensorFlow loading is normal; training on GPU is done in Colab |
| Poor predictions | One item, plain background, good light; check the confusion matrix and add data |
