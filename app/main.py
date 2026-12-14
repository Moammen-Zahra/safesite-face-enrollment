
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from app.api.enrollment import router as enrollment_router
from app.database import models  # noqa: F401


app = FastAPI(
    title="SafeSite Face Enrollment API",
    description=(
        "Internal API for worker face enrollment "
        "and encrypted face embedding storage."
    ),
    version="1.0.0",
)


app.include_router(
    enrollment_router,
    prefix="/api/v1",
)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": "SafeSite Face Enrollment API",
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

    paths = openapi_schema.get("paths", {})
    enrollment_path = paths.get(
        "/api/v1/enrollment/face/{worker_id}"
    )

    if enrollment_path:
        post_operation = enrollment_path.get("post")

        if post_operation:
            request_body = post_operation.get("requestBody", {})
            content = request_body.get("content", {})
            multipart = content.get("multipart/form-data")

            if multipart:
                schema = multipart.get("schema", {})
                properties = schema.get("properties", {})
                frames = properties.get("frames")

                if frames:
                    frames["type"] = "array"
                    frames["items"] = {
                        "type": "string",
                        "format": "binary",
                    }

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
