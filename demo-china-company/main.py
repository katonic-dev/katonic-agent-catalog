"""Entry point: uvicorn main:app"""

from china_company.app import create_app

app = create_app()
