# Graph Data Explorer (GDE) 2.0

A visual graph editor for creating, exploring, and managing data graphs. GDE uses file-based storage for graphs (`.gde.json` files) and can connect to external databases for data exploration.

## Key Features

- **File-based Storage**: Graphs are saved as JSON files on your local machine using the browser's File System Access API
- **Visual Graph Editor**: Create and connect nodes with an intuitive drag-and-drop interface
- **Multiple Node Types**: Person, Organization, Document, Event, Location, and more
- **Database Adapters**: Connect to PostgreSQL (and more coming) to explore external data
- **Dark/Light Theme**: Toggle between themes for comfortable viewing
- **Keyboard Shortcuts**: Quick access to common operations

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────────┐  │
│  │ Vue Flow │  │  Stores  │  │   File Manager           │  │
│  │  Graph   │  │  (Pinia) │  │  - Browser File API      │  │
│  │          │  │          │  │  - localStorage prefs    │  │
│  └──────────┘  └──────────┘  └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Backend (optional)                        │
│  ┌──────────────────────┐  ┌────────────────────────────┐  │
│  │   Health Check API   │  │  Database Adapters API     │  │
│  │                      │  │  - PostgreSQL              │  │
│  └──────────────────────┘  └────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

- **Frontend**: Vue 3 SPA with PrimeVue components and Vue Flow for graph visualization (port 3333)
- **Backend**: FastAPI server providing database adapter endpoints (port 7777) - *optional for basic usage*

## Quick Start

### Prerequisites

- **Node.js 20+** with [bun](https://bun.sh/) package manager
- **Python 3.13+** with [uv](https://docs.astral.sh/uv/) (only needed for database adapters)

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd gde

# Install frontend dependencies
cd frontend
bun install

# Start the development server
bun run dev
```

The application will be available at: **http://localhost:3333**

### Optional: Backend for Database Adapters

If you want to connect to external databases (PostgreSQL, etc.):

```bash
cd backend
uv sync
uv run uvicorn gde.main:app --reload --port 7777
```

## Usage Guide

### Creating a New Graph

1. The application starts with an empty graph
2. **Double-click** on the canvas to create a new node
3. Edit the node properties in the dialog that appears
4. Click **Save** to confirm

### Working with Nodes

| Action | How To |
|--------|--------|
| Create node | Double-click on empty canvas |
| Create node (specific type) | Drag from **Nodes** panel on the right |
| Edit node | Double-click on a node |
| Move node | Click and drag the node |
| Delete node | Select node and press `Delete` or `Backspace` |

### Working with Edges (Connections)

| Action | How To |
|--------|--------|
| Create edge | Drag from a node's handle to another node's handle |
| Create edge (link mode) | Click **Link** button, click source node, then click target node |
| Edit edge | Double-click on an edge |
| Delete edge | Select edge and press `Delete` or `Backspace` |

### Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+N` / `Cmd+N` | New file |
| `Ctrl+O` / `Cmd+O` | Open file |
| `Ctrl+S` / `Cmd+S` | Save file |
| `Ctrl+Shift+S` / `Cmd+Shift+S` | Save file as |
| `Delete` / `Backspace` | Delete selected nodes/edges |

### File Operations

- **New**: Creates an empty graph (prompts to save if there are unsaved changes)
- **Open**: Opens a `.gde.json` file from your computer
- **Save**: Saves the current graph (uses File System Access API on supported browsers)
- **Save As**: Saves the graph with a new name/location

The filename and unsaved indicator (`*`) are shown in the toolbar.

### Navigation

| Action | How To |
|--------|--------|
| Pan | Click and drag on empty canvas |
| Zoom | Mouse scroll wheel |
| Fit to view | Click the **Fit View** button (arrows icon) |
| Minimap | Use the minimap in the bottom-left corner |

### Right Panel Tabs

1. **Database**: Connect to external databases and browse their data
2. **Nodes**: Drag node types onto the canvas to create nodes
3. **Fields**: Field management (coming soon)

### Node Types

GDE comes with built-in node types:

| Type | Icon | Description |
|------|------|-------------|
| Default | Circle | Basic node with a label |
| Person | User | People with name, email, phone |
| Organization | Building | Companies with name, industry, website |
| Location | Map marker | Places with address, coordinates |
| Event | Calendar | Events with date and description |
| Document | File | Documents with title, content, author |
| Titled | Bookmark | Nodes with title bar |
| Icon | Star | Icon-based display |
| Image | Image | Image-based display |

### GDE File Format

Graphs are saved as `.gde.json` files with the following structure:

```json
{
  "gde": {
    "version": "2.0",
    "name": "My Graph",
    "created": "2024-01-01T00:00:00.000Z",
    "modified": "2024-01-01T00:00:00.000Z"
  },
  "nodes": [...],
  "edges": [...],
  "layout": {
    "viewport": { "x": 0, "y": 0, "zoom": 1 },
    "positions": { "node_id": { "x": 100, "y": 200 } }
  },
  "nodeTypes": [],
  "edgeTypes": [],
  "connections": [],
  "settings": {}
}
```

## Development

### Running Tests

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

### Building for Production

**Frontend**:
```bash
cd frontend
bun run build
```

**Backend**:
```bash
cd backend
uv build
```

### Code Quality

**Backend**:
```bash
cd backend
uv run ruff check gde/          # Linting
uv run ruff format gde/         # Formatting
uv run basedpyright             # Type checking
```

## Database Adapters

GDE can connect to external databases to explore and import data. Currently supported:

- **PostgreSQL**: Full support for tables, relationships, and queries

To use database adapters:

1. Start the backend server (see Quick Start)
2. Go to the **Database** tab in the right panel
3. Click **Add Connection** and configure your database
4. Browse tables and drag records onto the canvas

## Troubleshooting

### Common Issues

1. **File save doesn't work**: Some browsers don't support the File System Access API. Use "Save As" which falls back to downloading the file.

2. **Frontend can't connect to backend**: Ensure the backend is running on port 7777. The backend is optional for basic graph editing.

3. **Changes not persisted**: Make sure to save your file before closing. The `*` indicator shows unsaved changes.

### Browser Compatibility

GDE works best in modern browsers that support the File System Access API:
- Chrome/Edge 86+
- Opera 72+

For other browsers, file save will use the download fallback.

## License

[Add your license here]
