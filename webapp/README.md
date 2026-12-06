# Website: Flask, Streamlit and FastAPI

One project, three front ends. They share the same data and models, so the numbers match.

```
webapp/content.py   reads the CSV reports      (shared)
webapp/models.py    Random Forest + K-Means    (shared)
webapp/             Flask website: HTML, CSS, Bootstrap 5, Chart.js
streamlit_app/      Streamlit dashboard: one Python script
api/                FastAPI service: JSON API with automatic docs
```

## Install and run

```
pip install -r requirements-web.txt
python pipeline.py                       # creates output/analysis_ready_hotel_bookings.csv
```

| Framework | Command | Open |
|---|---|---|
| Flask | `python -m webapp` | http://127.0.0.1:5000 |
| Streamlit | `streamlit run streamlit_app/app.py` | http://localhost:8501 |
| FastAPI | `uvicorn api.main:app --reload` | http://127.0.0.1:8000/docs |

The first start of any of them builds the two prediction models (about 30 seconds) and saves
them in `webapp/models/` (not committed). The other two reuse them.

## When to use which

| | Flask | Streamlit | FastAPI |
|---|---|---|---|
| What it is | Full website with templates | Data app in pure Python | JSON API for other programs |
| Look | Fully custom (Bootstrap, Chart.js) | Ready-made widgets | Swagger docs page |
| Best for | The polished project website | Quick interactive dashboards | Letting an app or script call the model |
| Code size | Many files | One file | One file |

## FastAPI endpoints

`GET /health`, `/summary`, `/monthly`, `/segments`, `/options`, `/models/supervised`,
`/models/unsupervised` and `POST /predict`.

```
curl -X POST http://127.0.0.1:8000/predict -H "content-type: application/json" \
     -d "{\"lead_time\": 240, \"special_requests\": 0}"
```

Every field has a default, so `{}` is a valid request. Out-of-range values return HTTP 422.

## Tests

```
python -m pytest webapp api streamlit_app -q
python -m flake8 .
```
