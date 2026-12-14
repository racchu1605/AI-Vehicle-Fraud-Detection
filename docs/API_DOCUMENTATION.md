# API Documentation

Base URL (Development): `http://127.0.0.1:8000`
Interactive OpenAPI Docs: `http://127.0.0.1:8000/docs`

All `/api/*` endpoints except `/api/health` and `/api/auth/login` require an `Authorization: Bearer <JWT_TOKEN>` header.

## Authentication
- `POST /api/auth/login` — Authenticates username/password and returns JWT `access_token` and user metadata.
- `GET /api/auth/me` — Returns current authenticated admin profile.
- `POST /api/auth/change-password` — Updates admin password after verifying `current_password`.

## AI Detection & Verification
- `GET /api/detection/samples` — Lists built-in synthetic Indian vehicle test images.
- `POST /api/detection/analyze` — Multipart upload (`file` JPG/JPEG/PNG, optional `checkpoint_name`, `observed_vehicle_type`, `observed_colour`, `observed_manufacturer`). Runs YOLOv8 + OpenCV + EasyOCR + Fraud Engine + Blockchain Append.
- `POST /api/detection/analyze-sample/{filename}` — Runs the same AI + Fraud + Blockchain pipeline on a built-in sample image.
- `POST /api/detection/manual-verify` — Runs fraud checks and blockchain logging for manually entered plate text & observed vehicle attributes.
- `POST /api/detection/correct/{transaction_id}` — Submits corrected OCR plate text, re-evaluates fraud rules, and appends a `MANUAL_CORRECTION_REVERIFY` block to the ledger.

## Indian Vehicle Sample Database (Local SQLite)
- `GET /api/vehicles` — Lists fictional Indian sample vehicles with optional `search`, `reg_status`, `vehicle_type` query parameters.
- `GET /api/vehicles/{registration_number}` — Fetches a single vehicle record.
- `POST /api/vehicles` — Creates a new fictional sample vehicle record.
- `PUT /api/vehicles/{registration_number}` — Updates vehicle details or registration status (`ACTIVE`, `EXPIRED`, `SUSPENDED`, `BLACKLISTED`).
- `DELETE /api/vehicles/{registration_number}` — Removes a sample vehicle record.

## Dashboard, Monitoring & Verifications
- `GET /api/dashboard/stats` — Returns KPI counts, Recharts distributions, timeline buckets, checkpoint metrics, fraud alerts, and blockchain health.
- `GET /api/verifications` — Lists verification history (`status`, `search`, `limit`, `offset`).
- `GET /api/verifications/{transaction_id}` — Returns full verification details and matched DB record.
- `GET /api/monitoring/live` — Returns live simulated traffic checkpoint feed and active checkpoint summary.

## Blockchain Explorer
- `GET /api/blockchain/blocks` — Returns all persisted blocks plus full integrity verification report.
- `GET /api/blockchain/blocks/{block_index}` — Returns a single block and parsed JSON payload.
- `GET /api/blockchain/verify` — Executes full SHA-256 chain verification from Block #0 to tip.
- `POST /api/blockchain/demo-tamper` — Live demonstration tool: alters a block field in SQLite without updating hashes so tamper detection can be demonstrated.
- `POST /api/blockchain/demo-restore` — Restores the demo-tampered block back to its original valid state.

## Reports & Settings
- `GET /api/reports/csv` — Downloads CSV export of verification records (supports `?status=...`).
- `GET /api/reports/pdf/summary` — Downloads multi-row Summary Audit PDF (supports `?status=...`).
- `GET /api/reports/pdf/{transaction_id}` — Downloads individual Vehicle Verification Certificate PDF with visual evidence and SHA-256 proof.
- `GET /api/settings` — Returns system thresholds and live AI/OCR engine diagnostics.
- `PUT /api/settings` — Updates OCR confidence threshold, duplicate window minutes, YOLOv8 threshold, and active checkpoint.
