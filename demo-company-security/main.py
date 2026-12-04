"""Entry point: uvicorn main:app"""

from company_security.app import create_app

app = create_app()
