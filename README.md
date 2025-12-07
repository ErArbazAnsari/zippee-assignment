# Task Manager API

A RESTful API for task management with user authentication, built with Flask, JWT, and SQLite.

## 📋 Project Structure

```
server/
├── main.py              # Application entry point and factory
├── config.py            # Configuration management
├── requirements.txt     # Python dependencies
├── tests.py             # Test suite
├── controllers/
│   └── auth.py          # Authentication logic (register, login)
├── routes/
│   └── routes.py        # Task CRUD operations endpoints
└── db/
    ├── __init__.py      # Database module initialization
    └── db.py            # Database initialization and connection management
```

## 🛠️ Tech Stack

-   **Framework**: Flask 3.0.0
-   **Authentication**: Flask-JWT-Extended 4.5.3
-   **Database**: SQLite3
-   **API Documentation**: Flasgger (Swagger UI)
-   **Security**: Werkzeug (password hashing)

## 📦 Setup & Installation

```bash
# Navigate to server directory
cd server

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the server
python main.py
```

The API will be available at: `http://localhost:5000`

Swagger/Flasgger documentation at: `http://localhost:5000/apidocs`

-   after register user/ login to get token
-   take that token and use it in the Authorization header for task endpoints (we can use swagger UI to test endpoints add your

```txt
Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc2NTExMjI0MCwianRpIjoiNzU4M2FiMzUtOTlmZC00NzdlLWIxMTctNWY4NmFhNzRhYTlhIiwidHlwZSI6ImFjY2VzcyIsInN1YiI6IjIiLCJuYmYiOjE3NjUxMTIyNDAsImV4cCI6MTc2NTExMzE0MH0.Qq4dTQA2MnyHCU6sSMk2isqilIGvZSGaGfOuNmYv6mE
```

)

## 🔐 Authentication

### Register User

**POST** `/auth/register`

```json
{
    "username": "user",
    "email": "user@example.com",
    "password": "password123"
}
```

Response: `201 Created` or `400 Bad Request` (if user exists)

### Login User

**POST** `/auth/login`

```json
{
    "username": "user",
    "password": "password123"
}
```

Response: `200 OK` with JWT token

```json
{
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

## 📝 Task Management Endpoints

All task endpoints require JWT token in the `Authorization` header:

```
Authorization: Bearer <access_token>
```

### Get All Tasks

**GET** `/tasks`

Query Parameters:

-   `page` (optional): Page number (default: 1)
-   `per_page` (optional): Items per page (default: 10)
-   `completed` (optional): Filter by completion status (`true` or `false`)

Example: `GET /tasks?page=1&per_page=5&completed=false`

Response: `200 OK`

```json
{
    "tasks": [
        {
            "id": 1,
            "title": "Buy milk",
            "description": "Get milk from store",
            "completed": false,
            "created_at": "2025-12-07 10:30:00",
            "updated_at": "2025-12-07 10:30:00",
            "user_id": 1
        }
    ],
    "total": 10,
    "pages": 2,
    "current_page": 1
}
```

### Get Specific Task

**GET** `/tasks/{id}`

Response: `200 OK` or `404 Not Found`

### Create Task

**POST** `/tasks`

```json
{
    "title": "Buy milk",
    "description": "Get milk from store",
    "completed": false
}
```

Response: `201 Created`

### Update Task

**PUT** `/tasks/{id}`

```json
{
    "title": "Buy milk and bread",
    "description": "Get milk and bread from store",
    "completed": false
}
```

Response: `200 OK` or `404 Not Found`

### Delete Task

**DELETE** `/tasks/{id}`

Response: `200 OK` or `404 Not Found`

## 🗄️ Database Schema

### Users Table

```sql
CREATE TABLE user (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT UNIQUE NOT NULL,
  email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL
);
```

### Tasks Table

```sql
CREATE TABLE task (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  description TEXT,
  completed BOOLEAN NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  user_id INTEGER NOT NULL,
  FOREIGN KEY (user_id) REFERENCES user (id)
);
```

## ⚙️ Configuration

Configure via `config.py` or environment variables:

-   `DB_URL`: Database path (default: `./db/database.db`)
-   `JWT_SECRET_KEY`: Secret key for JWT (default: `your-secret-key-change-in-production`)

**⚠️ Important**: Change `JWT_SECRET_KEY` in production!

## 📚 API Usage Examples

```bash
# 1. Register a user
curl -X POST http://localhost:5000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"john","email":"john@example.com","password":"pass123"}'

# 2. Login and get token
TOKEN=$(curl -X POST http://localhost:5000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"john","password":"pass123"}' | jq -r '.access_token')

# 3. Create a task
curl -X POST http://localhost:5000/tasks \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Buy milk","description":"Get milk from store","completed":false}'

# 4. Get all tasks
curl -X GET "http://localhost:5000/tasks?page=1&per_page=10" \
  -H "Authorization: Bearer $TOKEN"

# 5. Get specific task (ID: 1)
curl -X GET http://localhost:5000/tasks/1 \
  -H "Authorization: Bearer $TOKEN"

# 6. Update a task
curl -X PUT http://localhost:5000/tasks/1 \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Buy milk and bread","completed":false}'

# 7. Delete a task
curl -X DELETE http://localhost:5000/tasks/1 \
  -H "Authorization: Bearer $TOKEN"
```

## ✨ Key Features

-   ✅ User registration and authentication with JWT tokens
-   ✅ Task CRUD operations with user isolation
-   ✅ Pagination support (configurable items per page)
-   ✅ Task filtering by completion status
-   ✅ Timestamp tracking (created_at, updated_at)
-   ✅ Password hashing with Werkzeug
-   ✅ Interactive API documentation with Swagger UI
-   ✅ SQLite database with proper schema and constraints
-   ✅ Error handling with appropriate HTTP status codes

## 🧪 Testing

Run tests with:

```bash
python tests.py
```

## 📝 Notes

-   Each user can only see and modify their own tasks
-   All timestamps are in UTC
-   Task descriptions are optional
-   Database is created automatically on first run
-   JWT tokens can be configured for expiration in production
