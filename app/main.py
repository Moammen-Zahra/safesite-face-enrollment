
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from app.api.enrollment import router as enrollment_router
from app.database import models  # noqa: F401 - register SQLAlchemy models


app = FastAPI(
    title="SafeSite Face Enrollment API",
    version="0.2.0",
    description="Face enrollment service for SafeSite workers.",
)


app.include_router(
    enrollment_router,
    prefix="/api/v1",
)


@app.get("/health", tags=["Health"])
def health():
    return {
        "status": "ok",
        "service": "safesite-face-enrollment",
    }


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

    enrollment_path = "/api/v1/enrollment/face/{worker_id}"

    request_schema = openapi_schema["paths"][
        enrollment_path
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
