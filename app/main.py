from fastapi import FastAPI
from app.api.enrollment import router as enrollment_router
from app.core.config import settings
from app.database import models  # noqa: F401 - register SQLAlchemy models
from app.database.session import Base, engine
from fastapi.openapi.utils import get_openapi

app = FastAPI(
    title="SafeSite Face Enrollment API",
    version="0.1.0",
    description="Face enrollment service for SafeSite workers.",
)

# Development convenience. Use Alembic migrations before production.
Base.metadata.create_all(bind=engine)

app.include_router(enrollment_router, prefix="/api/v1")

@app.get("/health")
def health():
    return {"status": "ok", "service": "safesite-face-enrollment"}


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    openapi_schema["openapi"] = "3.0.3"

    request_schema = openapi_schema["paths"][
        "/api/v1/enrollment/face"
    ]["post"]["requestBody"]["content"]["multipart/form-data"]["schema"]

    schema_name = request_schema["$ref"].split("/")[-1]

    frames_schema = openapi_schema["components"]["schemas"][
        schema_name
    ]["properties"]["frames"]

    frames_schema["items"] = {
        "type": "string",
        "format": "binary",
    }

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi