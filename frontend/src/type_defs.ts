/**
 * Type Definitions for GDE 2.0
 *
 * Core types used throughout the application.
 * File-specific types are in services/fileService.ts
 */

// Re-export file service types for convenience
export type {
  GDEFile,
  GDEFileMetadata,
  NodeData,
  EdgeData,
  Layout,
  NodeTypeDefinition,
  EdgeTypeDefinition,
  FieldDefinition
} from './services/fileService'

export type { ConnectionConfig, ConnectionInfo } from './services/adapters'

/**
 * Node meta information for display purposes
 */
export interface NodeMetaInformation {
  node_type: string | null
  label: string | null
  display_type: 'color' | 'icon' | 'image' | 'general' | 'titled' | null
  display_value: string | null
}

/**
 * Vue Flow node layout position
 */
export interface VNGNodeLayout {
  x: number
  y: number
}

/**
 * Legacy v-network-graph node type (kept for compatibility)
 */
export interface VNGNode {
  [key: string]: unknown
}

/**
 * Legacy v-network-graph edge type (kept for compatibility)
 */
export interface VNGEdge {
  source: string
  target: string
  [key: string]: unknown
}

/**
 * GDE Node layout position
 */
export interface GDENodeLayout {
  x: number
  y: number
}

/**
 * GDE Node data interface
 */
export interface GDENodeData {
  _id?: string
  _key?: string
  label?: string
  node_type?: string
  [key: string]: unknown
}
