"""Entry point: uvicorn main:app"""

from company_data_analytics.app import create_app

app = create_app()
