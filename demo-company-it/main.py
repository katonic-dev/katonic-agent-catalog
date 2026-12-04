"""Entry point: uvicorn main:app"""

from company_it.app import create_app

app = create_app()
