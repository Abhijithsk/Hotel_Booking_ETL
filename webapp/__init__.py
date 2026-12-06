"""Booking Insights: a Flask website for the Hotel Booking ETL project."""
from flask import Flask

from . import content


def create_app(model_store=None):
    from .models import ModelStore
    from .routes import bp

    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False
    app.extensions["models"] = model_store or ModelStore()
    app.jinja_env.filters["pretty"] = content.pretty
    app.register_blueprint(bp)
    return app
