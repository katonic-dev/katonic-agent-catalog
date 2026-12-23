"""Entry point: uvicorn main:app"""

from japan_company.app import create_app

app = create_app()
