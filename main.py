"""Entry point for hosts like Railway (Railpack runs `python main.py`): serves GET /jobs."""
from jobfeed.server import serve

if __name__ == "__main__":
    serve()
