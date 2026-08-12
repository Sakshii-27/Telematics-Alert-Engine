# Telematics Alert Engine

A simple backend API built with FastAPI and SQLAlchemy to process telemetry data and generate alerts based on predefined rules.

## Project Structure

The project has a Python backend located in the `backend` directory.

- `backend/app/main.py`: Entry point for the FastAPI application.
- `backend/app/routes/`: Contains API endpoints for telemetry, rules, and alerts.
- `backend/app/database.py`: SQLAlchemy database configuration.
- `backend/requirements.txt`: Python dependencies.

## Technologies Used

- **FastAPI**: Modern, fast web framework for building APIs.
- **SQLAlchemy**: SQL toolkit and Object-Relational Mapping (ORM).
- **Pydantic**: Data validation and settings management.
- **Uvicorn**: ASGI web server implementation.

## How to Run

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   uvicorn app.main:app --reload
   ```

The API will be available at `http://localhost:8000`. You can also access the interactive API documentation at `http://localhost:8000/docs`.
