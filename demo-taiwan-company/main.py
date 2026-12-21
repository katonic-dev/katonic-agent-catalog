"""Entry point: uvicorn main:app"""

from taiwan_company.app import create_app

app = create_app()
