"""Entry point: uvicorn main:app"""

from manufacturer_demo.app import create_app

app = create_app()
