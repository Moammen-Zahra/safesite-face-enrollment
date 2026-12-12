
# SafeSite Face Enrollment API

A standalone face enrollment service for the SafeSite construction-site safety monitoring system.

The API uses InsightFace to extract face embeddings from submitted images, validates enrollment consistency, encrypts the final embedding, and stores it in the existing SafeSite SQL Server database.

## 1. Enrollment Workflow

- HR creates worker accounts through the main SafeSite backend.
- The .NET backend handles worker authentication and authorization.
- The website captures 20 face images from the worker's live camera session.
- The .NET backend sends the images and worker ID to this FastAPI service.
- FastAPI validates the images and extracts 20 InsightFace embeddings.
- The embeddings are averaged and normalized.
- Enrollment is rejected if the minimum sample-to-mean cosine similarity is below 0.5.
- The final 512-dimensional embedding is encrypted and saved in `dbo.FACE_ENCODING`.

This service only handles face enrollment and enrollment status. It does not implement authentication, face recognition, worker tracking, or camera management.

## 2. Requirements

- Python 3.11
- SQL Server 2016 SP1 or later
- ODBC Driver 18 for SQL Server
- Existing InsightFace `hybrid` model pack

The project does not include InsightFace model weights.

## 3. Setup

Create and activate a virtual environment:

```bash
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create the environment file:

```bash
copy .env.example .env
```

Configure the SQL Server connection, service API key, encryption key, and InsightFace model path in `.env`.

Put the existing InsightFace `hybrid` model pack under the configured model directory.

Run the API:

```bash
uvicorn app.main:app --reload
```

Open the API documentation:

```text
http://127.0.0.1:8000/docs
```

## 4. Database

This service connects to the existing `SafeSiteDb` SQL Server database.

It uses these existing tables:

### dbo.USER

Stores user account information and roles.

### dbo.WORKER

Stores worker information, including:

- `worker_id`
- `user_id`
- `full_name`
- `job_title`
- `phone`
- `status`
- `registered_at`

### dbo.FACE_ENCODING

Stores encrypted face embeddings:

- `face_id`
- `worker_id`
- `embedding`
- `image_path`
- `created_at`

The API does not create or modify database tables. The database schema is managed separately by the SafeSite SQL Server database script.

A worker is considered enrolled when at least one record exists for their `worker_id` in `dbo.FACE_ENCODING`.

## 5. API Authentication

The .NET backend is responsible for authenticating users and checking their permissions.

FastAPI uses an internal service API key for server-to-server communication.

Every enrollment request must include:

```http
X-Service-Key: YOUR_SERVICE_API_KEY
```

The service API key must never be exposed in website frontend code or browser requests.

## 6. API Endpoints

### Health Check

```http
GET /health
```

No authentication required.

### Check Enrollment Status

```http
GET /api/v1/enrollment/status/{worker_id}
```

Example:

```http
GET /api/v1/enrollment/status/15
X-Service-Key: YOUR_SERVICE_API_KEY
```

Example response:

```json
{
  "worker_id": 15,
  "enrollment_required": true
}
```

### Submit Face Enrollment

```http
POST /api/v1/enrollment/face/{worker_id}
```

Headers:

```http
X-Service-Key: YOUR_SERVICE_API_KEY
Content-Type: multipart/form-data
```

Send exactly 20 repeated multipart fields named `frames`, each containing one image.

Example:

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/enrollment/face/15" \
  -H "X-Service-Key: YOUR_SERVICE_API_KEY" \
  -F "frames=@frame01.jpg" \
  -F "frames=@frame02.jpg"
```

Repeat the frame field until all 20 images are included.

Successful response:

```json
{
  "success": true,
  "worker_id": 15,
  "message": "Face enrollment completed successfully",
  "embeddings_saved": 1
}
```

## 7. Enrollment Validation

Every submitted frame must:

- Be a valid image.
- Contain exactly one detected face.
- Have a detection score of at least 0.7.
- Produce a finite, normalized 512-dimensional embedding.
- Not exceed the configured maximum image size.

The final embedding is calculated by averaging the 20 sample embeddings and normalizing the result.

Consistency is calculated using cosine similarity between each sample embedding and the final mean embedding.

The minimum similarity must be at least 0.5. Otherwise, enrollment is rejected and no embedding is saved.

## 8. Face Embedding Storage

The final embedding is converted to float32 bytes and encrypted before storage.

The encrypted data is stored in:

```text
dbo.FACE_ENCODING.embedding
```

The encryption key is configured using:

```env
FACE_ENCRYPTION_KEY=
```

Keep this key secure and persistent. Losing or changing it makes previously stored embeddings impossible to decrypt.

Original uploaded images are not stored by this service. `image_path` remains NULL.

## 9. Configuration

Important environment variables:

| Variable | Description |
|---|---|
| `DATABASE_URL` | SQL Server connection string |
| `SERVICE_API_KEY` | Internal service authentication key |
| `FACE_ENCRYPTION_KEY` | Fernet encryption key |
| `INSIGHTFACE_MODEL_NAME` | InsightFace model pack name |
| `INSIGHTFACE_ROOT` | InsightFace model directory |
| `INSIGHTFACE_CTX_ID` | Execution device (`-1` CPU, `0` GPU) |
| `DETECTION_WIDTH` | Detection input width |
| `DETECTION_HEIGHT` | Detection input height |
| `MIN_DETECTION_SCORE` | Minimum face detection confidence |
| `MIN_CONSISTENCY` | Minimum enrollment consistency |
| `EXPECTED_FRAMES` | Required number of frames |
| `MAX_IMAGE_BYTES` | Maximum size per image |

## 10. Security and Deployment Notes

- Keep the service API key and encryption key private.
- Never expose internal API credentials to the website frontend.
- Use HTTPS in deployment.
- Do not log uploaded face images or raw embeddings.
- The .NET backend must verify worker identity and permissions before calling this service.
- Use a persistent secure backup for the encryption key.
- Ensure the SQL Server ODBC driver and InsightFace model files are available in the deployment environment.
