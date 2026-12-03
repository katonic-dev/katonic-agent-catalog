"""Entry point: uvicorn main:app"""

from uni_demo.app import create_app

app = create_app()
