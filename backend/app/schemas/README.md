# Backend Shared Pydantic Schemas (`backend/app/schemas/`)

Centralized request/response DTO contracts shared across FastAPI route modules and tests.
Individual endpoint files may keep small endpoint-specific payloads co-located, while cross-module contracts live here.

