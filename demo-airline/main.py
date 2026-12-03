"""Entry point: uvicorn main:app"""

from airline_demo.app import create_app

app = create_app()
