"""Entry point: uvicorn main:app"""

from utility_demo.app import create_app

app = create_app()
