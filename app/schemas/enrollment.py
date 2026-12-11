from pydantic import BaseModel

class EnrollmentResponse(BaseModel):
    success: bool
    worker_id: str
    message: str
    embeddings_saved: int = 0
