/**
 * File Service for GDE 2.0
 *
 * Uses browser's File System Access API with fallback to download/upload.
 * Files are saved client-side - no backend involved.
 */

import type { ConnectionConfig } from './adapters'

// File format interfaces
export interface GDEFileMetadata {
  version: string
  name: string
  created: string
  modified: string
  description?: string
}

export interface FieldDefinition {
  name: string
  type: string
  required?: boolean
  format?: string
  enum?: string[]
  default?: unknown
}

export interface NodeTypeDefinition {
  id: string
  name: string
  icon: string
  color: string
  titleField: string
  fields: FieldDefinition[]
  group?: string
}

export interface EdgeTypeDefinition {
  id: string
  name: string
  directed: boolean
  color: string
  style: 'solid' | 'dashed' | 'dotted'
}

export interface NodeData {
  id: string
  type: string
  data: Record<string, unknown>
  source?: {
    connection: string
    table: string
    key: string
  }
}

export interface EdgeData {
  id: string
  type: string
  source: string
  target: string
  sourceHandle?: string | null
  targetHandle?: string | null
  data?: Record<string, unknown>
}

export interface Layout {
  viewport: { x: number; y: number; zoom: number }
  positions: Record<string, { x: number; y: number }>
}

export interface PresentationConfig {
  startNode: string       // node ID
  expansionLevel: number  // 0 = start only, 1 = +neighbors, etc.
}

export interface GDEFile {
  gde: GDEFileMetadata
  connections: ConnectionConfig[]
  nodeTypes: NodeTypeDefinition[]
  edgeTypes: EdgeTypeDefinition[]
  nodes: NodeData[]
  edges: EdgeData[]
  layout: Layout
  settings: Record<string, unknown>
  presentation?: PresentationConfig
}

// File System Access API types
declare global {
  interface Window {
    showOpenFilePicker?: (options?: OpenFilePickerOptions) => Promise<FileSystemFileHandle[]>
    showSaveFilePicker?: (options?: SaveFilePickerOptions) => Promise<FileSystemFileHandle>
  }
}

interface OpenFilePickerOptions {
  types?: FilePickerAcceptType[]
  excludeAcceptAllOption?: boolean
  multiple?: boolean
}

interface SaveFilePickerOptions {
  suggestedName?: string
  types?: FilePickerAcceptType[]
}

interface FilePickerAcceptType {
  description: string
  accept: Record<string, string[]>
}

// File handle storage
let currentFileHandle: FileSystemFileHandle | null = null

// GDE file type configuration
const GDE_FILE_TYPES: FilePickerAcceptType[] = [
  {
    description: 'GDE Files',
    accept: { 'application/json': ['.gde.json', '.gde'] }
  }
]

/**
 * Check if File System Access API is available
 */
export function isFileSystemAccessSupported(): boolean {
  return 'showOpenFilePicker' in window && 'showSaveFilePicker' in window
}

/**
 * Create a new empty GDE file
 */
export function createNewFile(name = 'Untitled'): GDEFile {
  const now = new Date().toISOString()
  return {
    gde: {
      version: '2.0',
      name,
      created: now,
      modified: now
    },
    connections: [],
    nodeTypes: [],
    edgeTypes: [],
    nodes: [],
    edges: [],
    layout: {
      viewport: { x: 0, y: 0, zoom: 1 },
      positions: {}
    },
    settings: {}
  }
}

/**
 * Open a file using File System Access API
 */
export async function openFile(): Promise<{ file: GDEFile; handle: FileSystemFileHandle | null }> {
  if (isFileSystemAccessSupported()) {
    const [handle] = await window.showOpenFilePicker!({
      types: GDE_FILE_TYPES,
      multiple: false
    })

    const file = await handle.getFile()
    const content = await file.text()
    const data = JSON.parse(content) as GDEFile

    // Validate and migrate if needed
    validateAndMigrateFile(data)

    currentFileHandle = handle
    return { file: data, handle }
  } else {
    // Fallback: use file input
    return new Promise((resolve, reject) => {
      const input = document.createElement('input')
      input.type = 'file'
      input.accept = '.gde.json,.gde,.json'

      input.onchange = async () => {
        const file = input.files?.[0]
        if (!file) {
          reject(new Error('No file selected'))
          return
        }

        try {
          const content = await file.text()
          const data = JSON.parse(content) as GDEFile
          validateAndMigrateFile(data)
          resolve({ file: data, handle: null })
        } catch (e) {
          reject(e)
        }
      }

      input.click()
    })
  }
}

/**
 * Save file to current handle or show save picker
 */
export async function saveFile(
  data: GDEFile,
  handle?: FileSystemFileHandle | null
): Promise<FileSystemFileHandle | null> {
  // Update modified timestamp
  data.gde.modified = new Date().toISOString()

  if (isFileSystemAccessSupported()) {
    const targetHandle = handle || currentFileHandle

    if (targetHandle) {
      const writable = await targetHandle.createWritable()
      await writable.write(JSON.stringify(data, null, 2))
      await writable.close()
      return targetHandle
    } else {
      return saveFileAs(data)
    }
  } else {
    // Fallback: download file
    downloadAsFile(data, `${data.gde.name}.gde.json`)
    return null
  }
}

/**
 * Save file with a new name (Save As)
 */
export async function saveFileAs(data: GDEFile): Promise<FileSystemFileHandle | null> {
  // Update modified timestamp
  data.gde.modified = new Date().toISOString()

  if (isFileSystemAccessSupported()) {
    const handle = await window.showSaveFilePicker!({
      suggestedName: `${data.gde.name}.gde.json`,
      types: GDE_FILE_TYPES
    })

    const writable = await handle.createWritable()
    await writable.write(JSON.stringify(data, null, 2))
    await writable.close()

    currentFileHandle = handle
    return handle
  } else {
    downloadAsFile(data, `${data.gde.name}.gde.json`)
    return null
  }
}

/**
 * Download file as a browser download (fallback)
 */
export function downloadAsFile(data: GDEFile, filename: string): void {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}

/**
 * Get the current file handle
 */
export function getCurrentFileHandle(): FileSystemFileHandle | null {
  return currentFileHandle
}

/**
 * Set the current file handle
 */
export function setCurrentFileHandle(handle: FileSystemFileHandle | null): void {
  currentFileHandle = handle
}

/**
 * Clear the current file handle
 */
export function clearCurrentFileHandle(): void {
  currentFileHandle = null
}

/**
 * Validate and migrate file to current version
 */
function validateAndMigrateFile(data: GDEFile): void {
  // Ensure required fields exist
  if (!data.gde) {
    data.gde = {
      version: '2.0',
      name: 'Imported',
      created: new Date().toISOString(),
      modified: new Date().toISOString()
    }
  }

  if (!data.connections) data.connections = []
  if (!data.nodeTypes) data.nodeTypes = []
  if (!data.edgeTypes) data.edgeTypes = []
  if (!data.nodes) data.nodes = []
  if (!data.edges) data.edges = []
  if (!data.layout) {
    data.layout = {
      viewport: { x: 0, y: 0, zoom: 1 },
      positions: {}
    }
  }
  if (!data.settings) data.settings = {}

  // Future: add version migration logic here
  // if (data.gde.version === '1.0') { ... migrate to 2.0 ... }
}

/**
 * Export file service as object
 */
export const fileService = {
  isFileSystemAccessSupported,
  createNewFile,
  openFile,
  saveFile,
  saveFileAs,
  downloadAsFile,
  getCurrentFileHandle,
  setCurrentFileHandle,
  clearCurrentFileHandle
}

export default fileService
