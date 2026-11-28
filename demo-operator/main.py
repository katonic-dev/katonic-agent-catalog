"""Entry point: uvicorn main:app"""

from operator_demo.app import create_app

app = create_app()
