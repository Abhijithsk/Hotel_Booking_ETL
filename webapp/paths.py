"""Where the website finds the data, results and saved models."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "output" / "analysis_ready_hotel_bookings.csv"
REPORTS_DIR = ROOT / "reports"
SUPERVISED_RESULTS = ROOT / "supervised_model" / "results"
UNSUPERVISED_RESULTS = ROOT / "unsupervised_model" / "results"
MODELS_DIR = Path(__file__).resolve().parent / "models"

# Only these folders can be served through /charts/<area>/<file>.png
CHART_DIRS = {
    "eda": ROOT / "output" / "eda",
    "supervised": SUPERVISED_RESULTS / "charts",
    "unsupervised": UNSUPERVISED_RESULTS / "charts",
}
