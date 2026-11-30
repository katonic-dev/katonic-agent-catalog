"""Entry point: uvicorn main:app"""

from company_demo.app import create_app

app = create_app()
