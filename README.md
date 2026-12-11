# CreatorFlow

**CreatorFlow** is a Python-based media processing project designed to simplify file conversion and content preparation workflows for creators.

> 🚧 **Project status:** Early development. Image conversion (DEV-004/005) and Docker containerization (DEV-006) are implemented. PostgreSQL integration (DEV-007), readiness checks, baseline migration and database tests are implemented and verified locally. The updated GitHub Actions workflow and final DEV-007 merge are pending verification.

## Overview

CreatorFlow aims to provide a unified platform for processing images, videos, audio, and documents.

The long-term goal is to help content creators automate repetitive media preparation tasks.

## Current Functionality

- FastAPI application factory with configurable application metadata and debug mode.
- Environment-based configuration using Pydantic Settings.
- Health-check endpoint and automatically generated API documentation.
- Image validation for JPEG, PNG, and WebP files.
- In-memory image conversion between JPEG, PNG, and WebP using Pillow.
- Conversion options for JPEG/WebP quality and background color when flattening transparency for JPEG.
- REST API for uploading and converting images, with downloadable binary responses.
- Domain-specific exceptions mapped to structured HTTP error responses.
- Automated tests, code quality checks, and static type checking.
- Docker image and Docker Compose configuration with a non-root runtime user and HTTP healthcheck.

- PostgreSQL 17 with persistent Docker storage, asynchronous SQLAlchemy sessions and Alembic migrations.
- Database readiness endpoint and isolated PostgreSQL integration tests.

## Planned Features

- [x] Image format conversion core (Python service)
- [x] REST API endpoint for image conversion
- [x] Docker containerization
- [x] Database integration (implemented; final CI verification pending)
- [ ] Background task processing (Redis and Celery)
- [ ] Video format conversion
- [ ] Audio processing
- [ ] Document conversion
- [ ] Batch file processing
- [ ] REST API endpoints for other media processing

Image conversion is available through the REST API. The frontend and other media workflows are not yet available.

## Tech Stack

- **Python 3.12+** — Programming language
- **FastAPI** — Web API framework
- **Uvicorn** — ASGI server
- **Pydantic Settings** — Application configuration
- **python-multipart** — Multipart form and file upload parsing
- **Pillow** — Image decoding, validation, and conversion
- **PostgreSQL 17** — Relational database
- **SQLAlchemy 2.0** — Asynchronous database access and ORM foundation
- **asyncpg** — Asynchronous PostgreSQL driver
- **Alembic** — Database schema migrations
- **uv** — Dependency and environment management
- **pytest and pytest-cov** — Automated testing and coverage
- **HTTPX** — HTTP client used by API tests
- **Ruff** — Linting and formatting
- **mypy** — Static type checking
- **Docker and Docker Compose** — Container build and runtime
- **GitHub Actions** — Continuous integration

## Getting Started

### Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Git
- Docker with Docker Compose v2 for containerized PostgreSQL and integration tests

### Installation

Clone the repository:

```bash
git clone https://github.com/SAMSONOVprodby/creatorflow.git
cd creatorflow
```

Install dependencies from the committed lockfile:

```bash
uv sync --locked
```

### Configuration

The application uses Pydantic Settings. Default values are defined in `src/creatorflow/core/config.py`.

To customize local settings, copy `.env.example` to `.env`:

**PowerShell (Windows):**

```powershell
Copy-Item .env.example .env
```

**macOS/Linux:**

```bash
cp .env.example .env
```

Supported settings:

| Variable | Default in Settings | Description |
| --- | --- | --- |
| `APP_NAME` | `CreatorFlow` | Application title shown in API documentation |
| `APP_VERSION` | `0.1.0` | Application version |
| `DEBUG` | `false` | Enable or disable FastAPI debug mode |
| `ENVIRONMENT` | `development` | `development`, `testing`, or `production` |
| `DB_ENABLED` | `false` | Enable database integration |
| `DB_HOST` | `127.0.0.1` | PostgreSQL hostname |
| `DB_PORT` | `5432` | PostgreSQL port |
| `DB_USER` | `creatorflow` | Database username |
| `DB_PASSWORD` | Empty | Database password |
| `DB_NAME` | `creatorflow` | Database name |

Database integration is disabled by default in `Settings`, but enabled in `.env.example` and the main Docker Compose configuration. When enabled, a non-empty password is required. Replace the example password `change_me` before initializing the local database; never use it in production. Environment variables override values from `.env`.

The `.env` file is intended for local configuration and should not be committed. Use `.env.example` as the shareable template.

### Local Database Setup (DEV-007)

Create `.env` as described above and configure the database credentials. Start only PostgreSQL from the repository root:

```bash
docker compose up -d --wait db
```

Apply the migrations before starting the API:

```bash
uv run --locked alembic upgrade head
```

Inspect the current revision and check for supported schema differences:

```bash
uv run --locked alembic current
uv run --locked alembic check
```

The initial baseline revision is `9e914f393f1c`. No business tables have been introduced yet. Alembic uses the database settings independently of `DB_ENABLED`; `alembic check` detects supported differences against SQLAlchemy metadata, not every possible schema discrepancy.

The application creates an asynchronous engine and session factory during its lifespan when database integration is enabled, and disposes the engine on shutdown. Sessions are request-scoped; writes require an explicit transaction or commit. Startup alone does not establish database connectivity.

### Running the API

After applying migrations (if using PostgreSQL), start the development server from the repository root. To run without PostgreSQL, set `DB_ENABLED=false` in `.env` or the environment:

```bash
uv run uvicorn creatorflow.main:create_app --factory --reload
```

The server is available at `http://127.0.0.1:8000` by default. The `--factory` option tells Uvicorn to call `create_app()` to build the FastAPI application. `--reload` is intended for local development.

### Running with Docker (DEV-006/007)

Install Docker with the Docker Compose v2 plugin (Docker Desktop includes both). Clone the repository as described above. A local Python or uv installation is not required for this option.

Create `.env` and configure the database credentials first. From the repository root, run each command in order and proceed only if it succeeds:

```bash
docker compose build api
docker compose up -d --wait db
docker compose run --rm --no-deps api alembic upgrade head
docker compose up -d --wait api
docker compose ps
docker compose logs -f api
```

Open [Swagger UI](http://127.0.0.1:8000/docs) or check [application health](http://127.0.0.1:8000/health). The health endpoint should return HTTP 200 with `{"status": "ok"}`. Allow time for the container status to become `healthy`.

Check [database readiness](http://127.0.0.1:8000/ready) as well. Migrations run as a separate one-off command rather than during API startup to avoid competing migration attempts by multiple instances.

PostgreSQL uses the named volume `pg_data` and exposes port 5432 only on `127.0.0.1`. The API container connects to `db:5432` using credentials supplied through Compose.

To stop and remove the containers and Compose network while preserving database data:

```bash
docker compose down
```

**Warning:** `docker compose down -v` removes the database volume and its data. Changing initialization credentials in `.env` does not automatically update an existing PostgreSQL database.

The Dockerfile uses Python 3.12 slim and uv 0.13.8, installs locked production dependencies without development dependencies, and starts Uvicorn on port 8000 without reload. The application runs as `app` (UID/GID 10001). Compose sets `ENVIRONMENT=production` and `DEBUG=false`; it passes the required database settings explicitly and does not inject the entire local `.env` file into the container. The `.dockerignore` excludes local environments, secrets matching the configured patterns, tests and development caches from the build context.

The Docker healthcheck uses Python's standard library to request `/health` every 30 seconds, with a 5-second timeout, three retries and a 10-second start period. Compose uses `restart: unless-stopped`; an unhealthy status alone does not trigger a restart.

To verify the runtime user:

```bash
docker compose exec api id
```

Expected UID and GID: `10001`. Stop any locally running development server before starting Compose if port 8000 is occupied. Compose publishes port 8000 on host interfaces; this configuration is intended for local testing, not public deployment. Production deployment still requires appropriate network restrictions, HTTPS, request size and resource limits.

### API Endpoints

| Method | Path | Description | Expected response |
| --- | --- | --- | --- |
| `GET` | `/health` | Basic application health check | `200` with `{"status": "ok"}` |
| `GET` | `/ready` | Database readiness check | `200` or `503` |
| `POST` | `/api/v1/images/convert` | Convert an uploaded image | `200` with binary image data |
| `GET` | `/docs` | Interactive Swagger UI | `200` |
| `GET` | `/openapi.json` | Generated OpenAPI schema | `200` |

The root path `/` is not implemented and currently returns `404 Not Found`.

### Liveness and Readiness

`GET /health` checks HTTP application liveness independently of PostgreSQL. `GET /ready` checks database connectivity when database integration is enabled.

| Database state | HTTP status | Response |
| --- | --- | --- |
| Available | 200 | `{"status":"ready","database":"ok"}` |
| Disabled | 200 | `{"status":"ready","database":"disabled"}` |
| Unavailable or engine missing | 503 | `{"status":"not_ready","database":"unavailable"}` |

The database check executes `SELECT 1` with a three-second timeout covering connection acquisition and query execution. It does not validate migration status or schema correctness. Docker continues to use `/health` for its container healthcheck.

### Image Conversion API (DEV-005)

**Endpoint:** `POST /api/v1/images/convert`

Send a `multipart/form-data` request containing one image and the desired conversion settings. The supported input and output formats are JPEG, PNG, and WebP (non-animated images). All nine source/target combinations are supported, including re-encoding to the same format.

The file size limit is enforced at the application level.
Multipart requests may be buffered before endpoint execution.
A request body size limit should also be configured at the
reverse proxy level before public deployment.

| Field | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `file` | File | Yes | — | Source image; maximum 10 MiB |
| `target_format` | String | Yes | — | `jpeg`, `png`, or `webp` (`jpg` is not accepted) |
| `quality` | Integer | No | `85` | 1–100; used for JPEG and WebP, ignored for PNG |
| `background_color` | String | No | `#FFFFFF` | HEX color in `#RRGGBB` format; used when flattening transparency for JPEG |

The input must not exceed **10 MiB (10,485,760 bytes)** or **25,000,000 pixels**. The actual input format is detected from the file contents, not its extension. PNG and WebP preserve transparency; JPEG composites transparent pixels over the selected background color.

#### Example request

Start the API as described above and use an existing local file named `example.png`.

**PowerShell (Windows):**

```powershell
curl.exe --fail -X POST "http://127.0.0.1:8000/api/v1/images/convert" -F "file=@example.png" -F "target_format=jpeg" -F "quality=85" -F "background_color=#FFFFFF" --output converted.jpg
```

**macOS/Linux:**

```bash
curl --fail -X POST "http://127.0.0.1:8000/api/v1/images/convert" \
  -F "file=@example.png" \
  -F "target_format=jpeg" \
  -F "quality=85" \
  -F "background_color=#FFFFFF" \
  --output converted.jpg
```

Alternatively, open [Swagger UI](http://127.0.0.1:8000/docs), select the conversion endpoint, click **Try it out**, choose a file and target format, and execute the request.

#### Successful response

The API returns HTTP `200 OK` with the converted image as binary data, not JSON. For JPEG, the response headers include:

```http
HTTP/1.1 200 OK
Content-Type: image/jpeg
Content-Disposition: attachment; filename="converted.jpg"
```

| Target format | Content-Type | Download filename |
| --- | --- | --- |
| `jpeg` | `image/jpeg` | `converted.jpg` |
| `png` | `image/png` | `converted.png` |
| `webp` | `image/webp` | `converted.webp` |

The endpoint reads up to the input size limit plus one byte, closes the uploaded file, and runs synchronous image conversion in a worker thread to avoid blocking the event loop.

#### Error responses

Domain errors return `application/json` with an `error` code and a `message`.

| HTTP status | Error code | Meaning |
| --- | --- | --- |
| `413` | `image_too_large` | Input file or pixel limit exceeded |
| `415` | `unsupported_image_format` | Unsupported source format or animation |
| `422` | `invalid_image` | Empty, corrupt, or undecodable image |
| `422` | `invalid_conversion_options` | Invalid domain conversion settings |
| `500` | `image_conversion_failed` | Internal conversion failure |

Example domain error (`422`):

```json
{
  "error": "invalid_image",
  "message": "Corrupted image or invalid data"
}
```

Internal conversion failures return the generic message `Image conversion failed` without exposing internal exception details.

Missing required fields and invalid multipart parameter values return HTTP `422` using FastAPI's standard validation response with a `detail` array, rather than the domain error structure above.

### Image Conversion Core (DEV-004)

The conversion core is a reusable Python service used by the REST API. It can also be called directly. It supports all nine source/target combinations of JPEG, PNG, and WebP, including re-encoding to the same format.

**Input validation** is performed by `creatorflow.services.image_validator.validate_image(data)`. It accepts image bytes, detects the actual format using Pillow, verifies and decodes the image, and rejects:

- Empty, non-byte, or corrupt image data.
- Unsupported formats and animated images.
- Files larger than **10 MiB**.
- Images larger than **25,000,000 pixels**.

The limits apply to input files and image dimensions; they do not represent a fixed limit on decoded memory usage or output size.

**Conversion** is provided by `creatorflow.services.image_converter.PillowImageConverter`, which implements the `ImageConverter` protocol. Its `convert_image(data, options)` method returns a `ConversionResult` containing the output bytes, `ImageFormat`, and MIME type. All processing is performed in memory.

```python
from creatorflow.domain.image import ConversionOptions, ImageFormat
from creatorflow.services.image_converter import PillowImageConverter

with open("input.png", "rb") as source:
    image_bytes = source.read()

result = PillowImageConverter().convert_image(
    image_bytes,
    ConversionOptions(
        target_format=ImageFormat.JPEG,
        quality=85,
        background_color=(255, 255, 255),
    ),
)

with open("output.jpg", "wb") as destination:
    destination.write(result.data)

assert result.content_type == "image/jpeg"
```

This example uses local files only to demonstrate how to call the service. The converter itself does not write files.

| Option | Default | Behavior |
| --- | --- | --- |
| `target_format` | Required | `ImageFormat.JPEG`, `.PNG`, or `.WEBP` |
| `quality` | `85` | Integer from 1 to 100; used for JPEG and WebP, ignored for PNG |
| `background_color` | `(255, 255, 255)` | RGB tuple used to flatten transparent images when saving JPEG |

PNG and WebP output preserve transparency when present; JPEG does not support transparency, so transparent pixels are composited over the configured background. The converter also handles palette, grayscale, and CMYK input modes where appropriate.

The service exposes domain exceptions from `creatorflow.domain.exceptions`:

| Exception | Meaning |
| --- | --- |
| `InvalidImageError` | Invalid, corrupt, or undecodable image |
| `UnsupportedImageFormatError` | Unsupported source format or animation |
| `ImageTooLargeError` | Input file or pixel limit exceeded |
| `InvalidConversionOptionsError` | Invalid conversion settings |
| `ImageConversionError` | Other conversion/encoding failure |

These Python exceptions are mapped to HTTP responses by the API exception handler described above.

## Development Checks

Run the default test suite without PostgreSQL (database integration tests are skipped unless explicitly enabled):

```bash
uv run pytest -v
```

Run tests with coverage and enforce the minimum 80% threshold:

```bash
uv run pytest --cov=creatorflow --cov-report=term-missing --cov-fail-under=80
```

Check linting and formatting across the repository, and static types in application code:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
```

Check the dependency lockfile:

```bash
uv lock --check
```

Automatically format code:

```bash
uv run ruff format .
```

### Database Integration Tests

Integration tests use a separate PostgreSQL 17 Alpine container defined in `compose.test.yaml`, with project name `creatorflow-test`, host address `127.0.0.1:55432`, database and user `creatorflow_test`, and test-only password `local_test_only`. Storage uses tmpfs; test data is not retained when the container stops. Never use these credentials for a real database.

**PowerShell (Windows):**

```powershell
docker compose -f compose.test.yaml -p creatorflow-test up -d --wait
$env:RUN_DB_INTEGRATION = "1"
uv run --locked pytest tests/integration -v
Remove-Item Env:RUN_DB_INTEGRATION
docker compose -f compose.test.yaml -p creatorflow-test down
```

**macOS/Linux:**

```bash
docker compose -f compose.test.yaml -p creatorflow-test up -d --wait
RUN_DB_INTEGRATION=1 uv run --locked pytest tests/integration -v
docker compose -f compose.test.yaml -p creatorflow-test down
```

Run the full suite with coverage while the test database is running and `RUN_DB_INTEGRATION=1` is set to include the integration tests. The tests verify real connectivity, commit, rollback, exception handling, session cleanup, transaction isolation and readiness. They create and remove their own temporary test tables; CI additionally applies and checks migrations before running them.

The latest local full-suite verification reported 188 passing tests and 97.67% statement coverage. Without integration tests enabled, 181 tests passed and seven were skipped. The known Starlette TestClient HTTPX deprecation warning remains non-blocking.

## Continuous Integration

The GitHub Actions workflow (`.github/workflows/ci.yml`) runs on pull requests targeting `main` and pushes to `main`.

- **Python Quality Checks:** installs locked dependencies, runs Ruff lint and format checks, mypy and pytest with a minimum coverage threshold of 80%.
- **Docker Build & Healthcheck:** runs after successful Python checks, builds and loads the image using Docker Buildx with GitHub Actions caching, starts a container with production settings and waits up to 60 seconds for the HTTP health endpoint. Container logs are printed on failure and cleanup is attempted regardless of the result. The Docker job has a 10-minute timeout.

- **Database Integration Tests (`database`):** runs independently of `quality` on Ubuntu, starts a PostgreSQL 17 Alpine service container on port 55432, installs locked dependencies, runs `alembic upgrade head`, `alembic check`, and the seven integration tests with `RUN_DB_INTEGRATION=1`. GitHub Actions removes the service container after the job.

The `quality` job does not require PostgreSQL; `docker` depends on `quality`. The Docker smoke test runs with database integration disabled by default and checks HTTP availability, not the Docker health status itself. No image is published to a registry and no deployment is performed. The updated database workflow has been verified locally; GitHub Actions verification is pending before the DEV-007 merge.

## Project Structure

```text
creatorflow/
├── .github/
│   └── workflows/
│       └── ci.yml
├── migrations/
│   ├── versions/
│   │   └── 9e914f393f1c_initial_database_baseline.py
│   ├── env.py
│   └── script.py.mako
├── src/
│   └── creatorflow/
│       ├── api/
│       │   ├── routes/
│       │   │   ├── health.py
│       │   │   └── images.py
│       │   ├── schemas/
│       │   │   └── image.py
│       │   ├── dependencies.py
│       │   ├── exception_handlers.py
│       │   └── router.py
│       ├── core/
│       │   └── config.py
│       ├── db/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── health.py
│       │   └── session.py
│       ├── domain/
│       │   ├── exceptions.py
│       │   └── image.py
│       ├── services/
│       │   ├── image_converter.py
│       │   └── image_validator.py
│       ├── utils/
│       │   ├── colors.py
│       │   └── filenames.py
│       ├── __init__.py
│       ├── main.py
│       └── py.typed
├── tests/
│   ├── api/
│   │   ├── test_health.py
│   │   └── test_images.py
│   ├── domain/
│   │   └── test_image.py
│   ├── integration/
│   │   └── test_database_integration.py
│   ├── services/
│   │   ├── test_image_converter.py
│   │   └── test_image_validator.py
│   ├── utils/
│   │   └── test_colors.py
│   ├── conftest.py
│   ├── test_config.py
│   ├── test_database_unit.py
│   ├── test_filenames.py
│   └── test_main.py
├── .dockerignore
├── Dockerfile
├── alembic.ini
├── compose.yaml
├── compose.test.yaml
├── .env.example
├── pyproject.toml
├── uv.lock
└── README.md
```

Selected project files are shown; the structure will evolve as new modules are introduced.

## Roadmap

1. [x] Establish project tooling and testing.
2. [x] Implement initial reusable filename utility.
3. [x] Introduce the FastAPI application skeleton, configuration, and health endpoint.
4. [x] DEV-004: Implement image domain contracts, validation, conversion, and unit tests.
5. [x] DEV-005: Expose image conversion through a FastAPI upload/download endpoint.
6. [x] DEV-006: Docker containerization and CI.
7. [ ] DEV-007: Database integration (implemented and tested locally; final CI verification and merge pending).
8. [ ] DEV-008: Background task processing with Redis and Celery.
9. [ ] DEV-009: File storage.
10. [ ] DEV-010: Processing jobs.
11. [ ] DEV-011: Authentication and users.
12. [ ] Add batch processing and expand media-processing capabilities to video, audio, and documents.

## License

No license has been specified yet.
