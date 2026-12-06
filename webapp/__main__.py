"""Run the website: python -m webapp [--host H] [--port P] [--debug]."""
import argparse

from . import create_app


def main():
    ap = argparse.ArgumentParser(description="Booking Insights website")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--debug", action="store_true")
    args = ap.parse_args()
    app = create_app()
    store = app.extensions["models"]
    if not store.ready():
        print("Building the prediction models (about 30 seconds, only needed once)...")
        store.ensure()
    app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
