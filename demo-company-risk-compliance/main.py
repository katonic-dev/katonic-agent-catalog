"""Entry point: uvicorn main:app"""

from company_risk_compliance.app import create_app

app = create_app()
