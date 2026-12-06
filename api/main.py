"""FastAPI version: a JSON API with automatic docs at /docs.

Run:  uvicorn api.main:app --reload      then open http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager
from datetime import date
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from webapp import content
from webapp.models import DEFAULT_BOOKING, ModelStore

store = ModelStore()


@asynccontextmanager
async def lifespan(app):
    store.ensure()  # builds the models once if they are missing
    yield


app = FastAPI(
    title="Booking Insights API",
    description="Cancellation prediction, guest segments and model results for the "
                "Hotel Booking ETL project.",
    version="1.0", lifespan=lifespan)


class Booking(BaseModel):
    """One booking. Every field has a sensible default, so {} is a valid request."""
    hotel: str = DEFAULT_BOOKING["hotel"]
    arrival_date: date = Field(default_factory=lambda: date(2017, 8, 15))
    lead_time: int = Field(DEFAULT_BOOKING["lead_time"], ge=0, le=700)
    weekend_nights: int = Field(DEFAULT_BOOKING["weekend_nights"], ge=0, le=20)
    week_nights: int = Field(DEFAULT_BOOKING["week_nights"], ge=0, le=40)
    adults: int = Field(DEFAULT_BOOKING["adults"], ge=0, le=10)
    children: int = Field(DEFAULT_BOOKING["children"], ge=0, le=10)
    babies: int = Field(DEFAULT_BOOKING["babies"], ge=0, le=5)
    country: str = DEFAULT_BOOKING["country"]
    customer_type: str = DEFAULT_BOOKING["customer_type"]
    is_repeat_guest: Literal[0, 1] = 0
    market_segment: str = DEFAULT_BOOKING["market_segment"]
    distribution_channel: str = DEFAULT_BOOKING["distribution_channel"]
    deposit_type: str = DEFAULT_BOOKING["deposit_type"]
    meal: str = DEFAULT_BOOKING["meal"]
    reserved_room_type: str = DEFAULT_BOOKING["reserved_room_type"]
    avg_daily_rate: float = Field(DEFAULT_BOOKING["avg_daily_rate"], ge=0, le=1000)
    special_requests: int = Field(DEFAULT_BOOKING["special_requests"], ge=0, le=5)
    booking_changes: int = Field(DEFAULT_BOOKING["booking_changes"], ge=0, le=20)
    waiting_days: int = Field(DEFAULT_BOOKING["waiting_days"], ge=0, le=400)
    has_agent: Literal[0, 1] = 1
    has_company: Literal[0, 1] = 0
    previous_cancellations: int = Field(0, ge=0, le=30)
    previous_bookings_kept: int = Field(0, ge=0, le=80)


@app.get("/health", tags=["service"])
def health():
    return {"status": "ok", "models_ready": store.ready()}


@app.get("/summary", tags=["data"])
def summary():
    """Headline numbers for the dataset."""
    return content.overview()


@app.get("/monthly", tags=["data"])
def monthly():
    """Bookings and cancellations by arrival month."""
    return content.monthly()


@app.get("/models/supervised", tags=["results"])
def supervised_models():
    """Scores of the supervised models."""
    return content.supervised()


@app.get("/models/unsupervised", tags=["results"])
def unsupervised_models():
    """Scores of the clustering models."""
    return content.unsupervised()


@app.get("/segments", tags=["results"])
def segments():
    """The five K-Means guest segments."""
    return content.segment_cards()


@app.get("/options", tags=["prediction"])
def options():
    """The allowed values for every choice field."""
    return store.meta()["choices"]


@app.post("/predict", tags=["prediction"])
def predict(booking: Booking):
    """Cancellation probability, risk level, guest segment and what-if changes."""
    raw = booking.model_dump()
    raw["arrival_date"] = raw["arrival_date"].isoformat()
    values, errors = store.parse(raw)
    if errors:
        raise HTTPException(status_code=422, detail=errors)
    return store.predict(values)
