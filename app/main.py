"""
main.py
-------
The entrypoint. This is the file Docker actually runs
(see the CMD line in Dockerfile). It creates the FastAPI app and
plugs in the routes from api/routes.py.
"""

from fastapi import FastAPI
from api.routes import router

app = FastAPI(
    title="Enterprise Operations Copilot",
    description="A multi-agent system for internal support, compliance, and operations.",
    version="0.1.0",
)

app.include_router(router)


@app.get("/")
def root():
    return {"message": "Enterprise Operations Copilot is running. See /docs for the API."}
