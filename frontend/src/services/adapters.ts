/**
 * Adapter API Service
 *
 * Client for the GDE v2 multi-database adapter API.
 */

import axios from 'axios'

// V2 API base URL
const API_V2_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/api$/, '') + '/api/v2'

// Types
export interface ConnectionInfo {
  name: string
  adapter: string
  healthy: boolean
}

export interface ConnectionConfig {
  name: string
  adapter: string
  config: Record<string, unknown>
}

export interface EntityField {
  name: string
  type: string
  nullable: boolean
  default?: unknown
  max_length?: number | null
  // JSON-Schema-derived hints (present when a schema document drives the structure)
  enum?: Array<string | number | boolean | null>
  pattern?: string
  format?: string
  minimum?: number
  maximum?: number
  minLength?: number
  maxLength?: number
  description?: string
}

export interface EntityStructure {
  name: string
  entity_type: string
  fields: EntityField[]
  primary_key: string | string[] | null
  source_entity: string | null
  target_entity: string | null
}

export interface EntityData {
  entity_name: string
  records: Record<string, unknown>[]
  total_count: number | null
  offset: number
  limit: number
}

export interface LinkedData {
  source_id: string
  links: Array<{
    entity: string
    relationship: string
    direction: 'inbound' | 'outbound'
    records: Record<string, unknown>[]
  }>
}

// Adapter configurations for UI
export interface AdapterConfig {
  name: string
  label: string
  icon: string
  fields: Array<{
    key: string
    label: string
    type: 'text' | 'number' | 'password' | 'file' | 'json-file'
    default?: string | number
    required?: boolean
    // 'json-file' only: description shown under the drop zone
    help?: string
  }>
}

// Known adapter configurations
export const ADAPTER_CONFIGS: Record<string, AdapterConfig> = {
  postgresql: {
    name: 'postgresql',
    label: 'PostgreSQL',
    icon: 'pi pi-database',
    fields: [
      { key: 'host', label: 'Host', type: 'text', default: 'localhost', required: true },
      { key: 'port', label: 'Port', type: 'number', default: 5432, required: true },
      { key: 'database', label: 'Database', type: 'text', required: true },
      { key: 'user', label: 'Username', type: 'text', default: 'postgres', required: true },
      { key: 'password', label: 'Password', type: 'password', required: false },
      { key: 'schema', label: 'Schema', type: 'text', default: 'public' },
    ]
  },
  sqlite: {
    name: 'sqlite',
    label: 'SQLite',
    icon: 'pi pi-file',
    fields: [
      { key: 'path', label: 'Database File', type: 'file', required: true },
    ]
  },
  arangodb: {
    name: 'arangodb',
    label: 'ArangoDB',
    icon: 'pi pi-sitemap',
    fields: [
      { key: 'host', label: 'Host', type: 'text', default: 'localhost', required: true },
      { key: 'port', label: 'Port', type: 'number', default: 8529, required: true },
      { key: 'database', label: 'Database', type: 'text', required: true },
      { key: 'username', label: 'Username', type: 'text', default: 'root', required: true },
      { key: 'password', label: 'Password', type: 'password', required: false },
    ]
  },
  age: {
    name: 'age',
    label: 'Apache AGE',
    icon: 'pi pi-share-alt',
    fields: [
      { key: 'host', label: 'Host', type: 'text', default: 'localhost', required: true },
      { key: 'port', label: 'Port', type: 'number', default: 5432, required: true },
      { key: 'database', label: 'Database', type: 'text', required: true },
      { key: 'user', label: 'Username', type: 'text', default: 'postgres', required: true },
      { key: 'password', label: 'Password', type: 'password', required: false },
      { key: 'graph_name', label: 'Graph Name', type: 'text', required: true },
      {
        key: 'schema_json',
        label: 'Schema (optional)',
        type: 'json-file',
        required: false,
        help: 'JSON document describing vertices, edges, and relationships. Leave blank to infer structure from live data.',
      },
    ]
  }
}

// API functions
export const adapterApi = {
  /**
   * List available adapter types
   */
  async listAdapters(): Promise<string[]> {
    const response = await axios.get<string[]>(`${API_V2_BASE}/adapters`)
    return response.data
  },

  /**
   * List active connections
   */
  async listConnections(): Promise<ConnectionInfo[]> {
    const response = await axios.get<ConnectionInfo[]>(`${API_V2_BASE}/connections`)
    return response.data
  },

  /**
   * Create a new database connection
   */
  async createConnection(config: ConnectionConfig): Promise<{ status: string; name: string }> {
    const response = await axios.post(`${API_V2_BASE}/connections`, config)
    return response.data
  },

  /**
   * Close a database connection.
   * Pass deleteFile=true to also delete an uploaded database file from the server.
   */
  async closeConnection(name: string, deleteFile = false): Promise<{ status: string; name: string }> {
    const response = await axios.delete(`${API_V2_BASE}/connections/${name}`, {
      params: deleteFile ? { delete_file: true } : undefined
    })
    return response.data
  },

  /**
   * Upload a database file (e.g. SQLite .db) to the server.
   * Returns the server-side path to use in connection config.
   */
  async uploadDatabase(file: File): Promise<{ path: string; filename: string; size: number }> {
    const formData = new FormData()
    formData.append('file', file)
    const response = await axios.post(`${API_V2_BASE}/upload-database`, formData)
    return response.data
  },

  /**
   * List entities in a connection
   */
  async listEntities(connectionName: string): Promise<string[]> {
    const response = await axios.get<string[]>(
      `${API_V2_BASE}/connections/${connectionName}/entities`
    )
    return response.data
  },

  /**
   * Get entity structure/schema
   */
  async getEntityStructure(connectionName: string, entity: string): Promise<EntityStructure> {
    const response = await axios.get<EntityStructure>(
      `${API_V2_BASE}/connections/${connectionName}/entities/${entity}/structure`
    )
    return response.data
  },

  /**
   * Get entity data with pagination
   */
  async getEntityData(
    connectionName: string,
    entity: string,
    limit = 100,
    offset = 0
  ): Promise<EntityData> {
    const response = await axios.get<EntityData>(
      `${API_V2_BASE}/connections/${connectionName}/entities/${entity}/data`,
      { params: { limit, offset } }
    )
    return response.data
  },

  /**
   * Get a single record
   */
  async getRecord(
    connectionName: string,
    entity: string,
    recordId: string
  ): Promise<Record<string, unknown>> {
    const response = await axios.get(
      `${API_V2_BASE}/connections/${connectionName}/entities/${entity}/records/${recordId}`
    )
    return response.data
  },

  /**
   * Get linked data for a record
   */
  async getLinkedData(
    connectionName: string,
    entity: string,
    recordId: string,
    direction = 'both'
  ): Promise<LinkedData> {
    const response = await axios.get<LinkedData>(
      `${API_V2_BASE}/connections/${connectionName}/entities/${entity}/records/${recordId}/links`,
      { params: { direction } }
    )
    return response.data
  },

  /**
   * Execute a native query
   */
  async executeQuery(
    connectionName: string,
    query: string,
    params?: Record<string, unknown>
  ): Promise<Record<string, unknown>[]> {
    const response = await axios.post(
      `${API_V2_BASE}/connections/${connectionName}/query`,
      { query, params }
    )
    return response.data
  },

  /**
   * Create a record
   */
  async createRecord(
    connectionName: string,
    entity: string,
    data: Record<string, unknown>
  ): Promise<Record<string, unknown>> {
    const response = await axios.post(
      `${API_V2_BASE}/connections/${connectionName}/entities/${entity}/records`,
      { data }
    )
    return response.data
  },

  /**
   * Update a record
   */
  async updateRecord(
    connectionName: string,
    entity: string,
    recordId: string,
    data: Record<string, unknown>
  ): Promise<Record<string, unknown>> {
    const response = await axios.put(
      `${API_V2_BASE}/connections/${connectionName}/entities/${entity}/records/${recordId}`,
      { data }
    )
    return response.data
  },

  /**
   * Delete a record
   */
  async deleteRecord(
    connectionName: string,
    entity: string,
    recordId: string
  ): Promise<{ status: string }> {
    const response = await axios.delete(
      `${API_V2_BASE}/connections/${connectionName}/entities/${entity}/records/${recordId}`
    )
    return response.data
  },

  /**
   * Get global type definitions
   */
  async getGlobalTypes(): Promise<{ nodeTypes: Record<string, unknown>[]; edgeTypes: Record<string, unknown>[] }> {
    const response = await axios.get(`${API_V2_BASE}/global-types`)
    return response.data
  },

  /**
   * Save global type definitions
   */
  async saveGlobalTypes(data: { nodeTypes: Record<string, unknown>[]; edgeTypes: Record<string, unknown>[] }): Promise<{ status: string }> {
    const response = await axios.put(`${API_V2_BASE}/global-types`, data)
    return response.data
  }
}

export default adapterApi
