# SafeSite Face Enrollment API

Initial backend implementation for the agreed enrollment flow:

- HR creates worker accounts separately.
- The worker signs in and receives an access token.
- The mobile app captures 20 frames from a live camera session.
- The app uploads those frames to `POST /api/v1/enrollment/face`.
- The backend extracts 20 InsightFace embeddings, averages and normalizes them.
- Enrollment is rejected when the minimum sample-to-mean cosine similarity is below `0.5`.
- One 512-dimensional embedding is saved in `workers.face_embedding`.

## 1. Setup

Python 3.11 is recommended.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Put the existing InsightFace `hybrid` model pack under `models/` in the layout expected by InsightFace. The configured pack must provide the detection and recognition modules. This project does not contain model weights.

Run:

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## 2. Database

For local development, SQLite is used by default. The `workers` table contains:

- `worker_id`
- `full_name`
- `email`
- `password_hash`
- `role`
- `is_active`
- `face_embedding`
- `face_enrolled_at`

`face_embedding IS NULL` means the worker has not enrolled. The embedding is stored as a JSON array of 512 floats for portability. For PostgreSQL production, this can be migrated to `VECTOR(512)` with pgvector if desired.

HR account creation and login issuance are intentionally not implemented in this enrollment-only starter. The API expects an existing worker row and a valid JWT access token whose `sub` claim is the worker ID.

## 3. API

### Check enrollment status

```http
GET /api/v1/enrollment/status
Authorization: Bearer <access-token>
```

### Submit enrollment frames

```http
POST /api/v1/enrollment/face
Authorization: Bearer <access-token>
Content-Type: multipart/form-data
```

Send exactly 20 repeated multipart fields named `frames`, each containing one image frame.

Example with curl:

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/enrollment/face" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "frames=@frame01.jpg" \
  -F "frames=@frame02.jpg"
```

Repeat `-F "frames=@..."` until all 20 frames are included.

## 4. Enrollment validation

Every submitted frame must:
- decode as a valid image;
- contain exactly one detected face;
- have a detection score of at least `0.7`;
- produce a finite 512-dimensional normalized embedding.

The final embedding is the normalized mean of the 20 sample embeddings. Consistency is computed as the cosine similarity of each sample to that final mean. The lowest similarity must be at least `0.5`; otherwise the entire enrollment is rejected and nothing is saved.

## 5. Important integration notes

- The mobile app owns camera access and frame capture. It does not decide whether enrollment succeeds.
- The worker identity comes from the verified JWT, never from a client-supplied worker ID.
- The app should capture frames over time during a live session, not send 20 near-identical frames from one instant.
- The JWT secret must be shared with the authentication service and must be changed from the development placeholder.
- Do not log uploaded face images or embeddings.
- Use HTTPS in deployment.
- This starter uses `create_all` for local development. Use Alembic migrations for production.
- The existing custom `hybrid` model directory and actual notebook should be checked against the deployment environment before considering the integration complete.
