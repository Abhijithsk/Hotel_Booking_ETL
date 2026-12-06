"""Build the prediction models without starting the website."""
from .models import ModelStore

if __name__ == "__main__":
    ModelStore().ensure(force=True)
    print("Models saved.")
