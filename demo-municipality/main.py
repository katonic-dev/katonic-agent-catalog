"""Entry point: uvicorn main:app"""

from municipality_demo.app import create_app

app = create_app()
