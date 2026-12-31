"""Entry point: uvicorn main:app"""

from saudi_company.app import create_app

app = create_app()
