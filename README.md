# Graph Data Explorer (GDE)

A full-stack application for creating and exploring data graphs, with workflow execution capabilities. The project is structured with separate frontend and backend applications.

## Architecture

- **Frontend**: Vue 3 SPA with Vuetify 3 UI components (port 3333)
- **Backend**: FastAPI pure API server (port 8000)
- **Database**: ArangoDB graph database (port 8529)

## Prerequisites

### Required Software

- **Python 3.13+** with [uv](https://docs.astral.sh/uv/) package manager
- **Node.js 20+** with [bun](https://bun.sh/) package manager
- **ArangoDB 3.11+**

### Install Prerequisites

1. **Install uv (Python package manager)**:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **Install bun (JavaScript package manager)**:

   ```bash
   curl -fsSL https://bun.sh/install | bash
   ```

3. **Install ArangoDB**:

   **macOS (Homebrew)**:

   ```bash
   brew install arangodb
   ```

   **Ubuntu/Debian**:

   ```bash
   curl -OL https://download.arangodb.com/arangodb311/DEBIAN/Release.key
   sudo apt-key add Release.key
   echo 'deb https://download.arangodb.com/arangodb311/DEBIAN/ /' | sudo tee /etc/apt/sources.list.d/arangodb.list
   sudo apt-get update
   sudo apt-get install arangodb3
   ```

   **Or use Docker**:

   ```bash
   docker run -p 8529:8529 -e ARANGO_ROOT_PASSWORD=dev_password arangodb:3.11
   ```

## Setup Instructions

### 1. Database Setup

Start ArangoDB and create the database:

```bash
# Start ArangoDB (if installed locally)
arangod

# Or start with Docker
docker run -d --name arangodb -p 8529:8529 -e ARANGO_ROOT_PASSWORD=dev_password arangodb:3.11
```

Access ArangoDB web interface at <http://localhost:8529> and:

1. Login with username `root` and password `dev_password` (or your chosen password)
2. Create a new database called `gde_dev`

### 2. Environment Configuration

Create environment files for both backend and frontend:

**Backend Environment:**
```bash
cd backend
cp .env.example .env
```

Edit `backend/.env` with your configuration:
```bash
ENVIRONMENT=development
WEBSITE_BASE_URL=http://localhost:3333

# Database configuration
DB_HOSTS=http://localhost:8529
DB_NAME=gde_dev
DB_USERNAME=root
DB_PASSWORD=dev_password

# Add other backend-specific variables as needed
```

**Frontend Environment:**
```bash
cd frontend
cp .env.example .env
```

Edit `frontend/.env` with your configuration:
```bash
# API configuration
VITE_API_BASE_URL=http://localhost:8000

# App configuration
VITE_APP_TITLE=Graph Data Explorer

# Note: All frontend env vars must be prefixed with VITE_
```

### 3. Backend Setup

```bash
cd backend

# Install dependencies
uv sync

# Initialize database (if needed)
uv run gde --help  # Check available CLI commands
```

### 4. Frontend Setup

```bash
cd frontend

# Install dependencies
bun install
```

## Running the Application

You'll need **3 separate terminal windows/tabs**:

### Terminal 1: Database

```bash
# If using local ArangoDB
arangod

# If using Docker
docker start arangodb  # if container already exists
# or
docker run -d --name arangodb -p 8529:8529 -e ARANGO_ROOT_PASSWORD=dev_password arangodb:3.11
```

### Terminal 2: Backend API Server

```bash
cd backend
fastapi dev --host localhost --port 8000 app.py
```

The backend API will be available at: <http://localhost:8000>

### Terminal 3: Frontend Development Server

```bash
cd frontend
bun run dev
```

The frontend application will be available at: <http://localhost:3333>

## Accessing the Application

- **Frontend**: <http://localhost:3333>
- **Backend API**: <http://localhost:8000> (API documentation at /docs)
- **ArangoDB Web Interface**: <http://localhost:8529>

## Development Workflow

### Testing

**Backend tests**:

```bash
cd backend
uv run pytest
```

**Frontend tests**:

```bash
cd frontend
bun test
```

### Code Quality

**Backend linting and formatting**:

```bash
cd backend
uv run ruff check gde/          # Linting
uv run ruff format gde/         # Formatting
uv run basedpyright             # Type checking
```

**Frontend linting**:

```bash
cd frontend
bun run lint    # If configured
```

### Building for Production

**Backend**:

```bash
cd backend
uv build
```

**Frontend**:

```bash
cd frontend
bun run build
```

## Node Types

There are two types of node-types:

1. **Data node types**: JSON-defined schemas for creating graph data items (e.g., Person). These are defined in ArangoDB and allow adding fields according to node type when creating node/edge objects.

2. **Code node types**: Used in workflow execution with database references to node schemas so the UI can display proper fields and code can work with Pydantic/Arango models.

## Troubleshooting

### Common Issues

1. **Backend fails to start**: Check that ArangoDB is running and the database exists
2. **Frontend can't connect to API**: Ensure backend is running on port 8000
3. **Database connection issues**: Verify `.env` file database configuration
4. **Dependency issues**: Try `uv sync` (backend) or `bun install` (frontend)

### Port Conflicts

If you have port conflicts, you can change the ports:

- **Backend**: Change `--port 8000` to another port in the uvicorn command
- **Frontend**: Change port in `vite.config.js` or use `bun run dev --port 3334`
- **ArangoDB**: Use Docker with `-p 8530:8529` to map to a different host port

### Database Reset

To reset the database:

1. Drop the `gde_dev` database in ArangoDB web interface
2. Recreate it
3. Restart the backend server to reinitialize schemas
