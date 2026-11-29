"""Entry point: uvicorn main:app"""

from health_demo.app import create_app

app = create_app()
