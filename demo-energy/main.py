"""Entry point: uvicorn main:app"""

from energy_demo.app import create_app

app = create_app()
