# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Graph Data Explorer (GDE) is a full-stack application for creating and exploring data graphs, with workflow execution capabilities. The project has been restructured into separate frontend and backend applications with Docker containerization.

## Architecture

### Backend (Python/FastAPI) - `/backend`
- **FastAPI application** with Pydantic models and settings management
- **ArangoDB integration** via `arango-orm` for graph data storage
- **Database models** in `backend/gde/db/`: `UserGraph`, `NodeType`, `CollectionConfig`, `Node`, `Link`
- **API structure**: Class-based views using `fastapi-views` and custom `InferringRouter`
- **Node management**: `NodeManager` handles graph operations and user graph loading
- **CLI interface** via Typer for database operations and management
- **Pure API server**: No template rendering, serves JSON responses only

### Frontend (Vue 3/TypeScript) - `/frontend`
- **Standalone Vue 3 SPA** with Vuetify 3 for UI components
- **Pinia** for state management
- **Vue Flow** for modern graph visualization (transitioning from v-network-graph)
- **v-network-graph** for legacy graph visualization
- **CodeMirror** for code editing (JSON/Python syntax highlighting)
- **Vite** for build tooling and development server
- **Vue Router** for client-side routing

## Development Commands

### Using Docker (Recommended)
```bash
# Start development environment (all services)
./dc up

# View logs
./dc logs [service_name]

# Open shell in container
./dc shell backend
./dc shell frontend

# Stop environment
./dc down

# Rebuild containers
./dc rebuild

# Run tests
./dc test

# Database operations
./dc db:shell
./dc db:backup
```

### Backend Development (`/backend`)
```bash
# Install dependencies (uv is the primary package manager)
uv sync

# Start development server
uv run uvicorn gde.main:app --reload --port 7777

# Run tests with coverage (minimum 50% coverage required)
uv run pytest

# Type checking and linting
uv run basedpyright
uv run ruff check gde/
uv run ruff format gde/

# CLI operations
uv run gde --help
```

### Frontend Development (`/frontend`)
```bash
# Install dependencies (using bun as primary package manager)
bun install

# Development server (runs on port 3333, proxies API to :7777)
bun run dev

# Build for production
bun run build

# Run frontend tests (Vitest with jsdom)
bun run test
```

## Database Setup

The application requires ArangoDB. In Docker development, this is automatically configured. For local development, configure via environment variables in `.env`:
- `DB_HOSTS`: ArangoDB host(s)
- `DB_USERNAME`: Database username
- `DB_PASSWORD`: Database password
- `DB_NAME`: Database name

## Docker Configuration

### Development Environment
- **Frontend**: http://localhost:3333 (Vite dev server with HMR)
- **Backend API**: http://localhost:7777 (FastAPI with auto-reload)
- **ArangoDB**: http://localhost:8529 (Web interface)
- **Networking**: All services communicate via Docker network
- **Volumes**: Source code mounted for hot reloading

### Production Environment
- **Frontend**: Multi-stage build with Nginx serving static files
- **Backend**: Optimized Python container with non-root user
- **ArangoDB**: Persistent volumes with secrets management
- **Security**: Proper secrets handling, security headers
- **Reverse Proxy**: Nginx handles routing and static assets

## Key Concepts

### Node Types
Two categories of node types:
1. **Data node types**: JSON-defined schemas for creating graph data items
2. **Code node types**: Used in workflow execution with database references to node schemas

### Layouts vs User Graphs
The project is transitioning from "user graphs" to "layouts" - layouts only store node positions and IDs, with actual data fetched dynamically.

### Collections and Schemas
- Dynamic field validation based on `NodeType.fields_schema`
- Support for custom field types (location, IP, domain, etc.)
- Collection configuration managed via `CollectionConfig` model

## File Structure

```
├── backend/                 # FastAPI backend application
│   ├── gde/                # Main Python package
│   │   ├── api.py          # API routes and endpoints
│   │   ├── db/             # Database models
│   │   ├── utils/          # Utilities and node management
│   │   └── main.py         # FastAPI app entry point
│   ├── tests/              # Backend tests
│   ├── Dockerfile          # Development Docker image
│   ├── Dockerfile.prod     # Production Docker image
│   └── pyproject.toml      # Python dependencies
├── frontend/               # Vue 3 frontend application
│   ├── src/                # Source code
│   │   ├── components/     # Vue components
│   │   ├── stores/         # Pinia stores
│   │   ├── router.js       # Vue Router configuration
│   │   └── main.js         # App entry point
│   ├── js_tests/           # Frontend tests
│   ├── Dockerfile          # Development Docker image
│   ├── Dockerfile.prod     # Production Docker image (with Nginx)
│   └── package.json        # Frontend dependencies
├── docker-compose.dev.yml  # Development environment
├── docker-compose.prod.yml # Production environment
├── dc                      # Docker helper script
└── CLAUDE.md              # This file
```

## Testing

- **Backend**: pytest with coverage reporting (50% minimum coverage)
- **Frontend**: Vitest with jsdom environment
- **Docker Testing**: Use `./dc test` to run all tests in containers

## Development Notes

- **Clean Separation**: Frontend and backend are completely separate applications
- **API Communication**: Frontend communicates with backend via HTTP API only
- **Package Management**: uv for Python (backend), bun for JavaScript (frontend)
- **Graph Visualization**: Migrating from v-network-graph to Vue Flow for better performance
- **Environment**: Variables loaded from `.env` file with testing overrides
- **CORS**: Backend configured to allow frontend origins
- **Development Workflow**: Use `./dc` script for common Docker operations
- **Hot Reloading**: Both frontend and backend support hot reloading in development

## DC Script Commands

The `./dc` script provides convenient shortcuts for Docker operations:

**Development**: `up`, `down`, `restart`, `build`, `rebuild`, `logs`, `shell`, `ps`
**Production**: `prod:up`, `prod:down`, `prod:build`, `prod:logs`
**Database**: `db:shell`, `db:backup`, `db:restore`
**Utilities**: `clean`, `install`, `test`, `lint`, `format`

Run `./dc help` for complete usage information.
- Usually the frontend and the API are already running in hot-reload dev server mode so you don't have to start them or restart them after changes.