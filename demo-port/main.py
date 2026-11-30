"""Entry point: uvicorn main:app"""

from port_demo.app import create_app

app = create_app()
