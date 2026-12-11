# Final Project - FastAPI Calculator

A FastAPI calculator application with JWT authentication, PostgreSQL,
and BREAD functionality. Supports addition, subtraction,
multiplication, division, exponentiation, and modulus.

## Running the Application

Build and start the Docker containers:

```bash
docker compose up --build -d
```

Open the application at http://localhost:8000

To stop the application:

```bash
docker compose down
```

## Running Tests Locally

Activate the virtual environment and install dependencies:

```bash
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

Make sure PostgreSQL is running, then execute:

```bash
DATABASE_URL="postgresql://postgres:postgres@localhost:5432/fastapi_test_db" pytest -v --run-slow
```

### Test Results

- Unit tests: 46 passed
- Integration tests: 99 passed
- End-to-end tests: 45 passed
- Total: 190 passed

## Docker Hub

https://hub.docker.com/r/jdzzz7/finalproject
