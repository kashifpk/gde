/**
 * Default Node and Edge Types for GDE 2.0
 *
 * These are built into the frontend and always available.
 * Users can add custom types in their files which are merged with these.
 */

import type { NodeTypeDefinition, EdgeTypeDefinition } from './services/fileService'

export const defaultNodeTypes: NodeTypeDefinition[] = [
  {
    id: 'default',
    name: 'Default',
    icon: 'pi pi-circle',
    color: '#6366f1',
    titleField: 'label',
    fields: [
      { name: 'label', type: 'string', required: true }
    ]
  },
  {
    id: 'person',
    name: 'Person',
    icon: 'pi pi-user',
    color: '#22c55e',
    titleField: 'name',
    fields: [
      { name: 'name', type: 'string', required: true },
      { name: 'email', type: 'string', format: 'email' },
      { name: 'phone', type: 'string' },
      { name: 'role', type: 'string' }
    ]
  },
  {
    id: 'organization',
    name: 'Organization',
    icon: 'pi pi-building',
    color: '#f59e0b',
    titleField: 'name',
    fields: [
      { name: 'name', type: 'string', required: true },
      { name: 'industry', type: 'string' },
      { name: 'website', type: 'string', format: 'url' },
      { name: 'location', type: 'string' }
    ]
  },
  {
    id: 'titled',
    name: 'Titled',
    icon: 'pi pi-file',
    color: '#8b5cf6',
    titleField: 'title',
    fields: [
      { name: 'title', type: 'string', required: true },
      { name: 'content', type: 'text' }
    ]
  },
  {
    id: 'general',
    name: 'General',
    icon: 'pi pi-box',
    color: '#64748b',
    titleField: 'label',
    fields: [
      { name: 'label', type: 'string', required: true },
      { name: 'content', type: 'text' }
    ]
  },
  {
    id: 'icon',
    name: 'Icon',
    icon: 'pi pi-star',
    color: '#ec4899',
    titleField: 'label',
    fields: [
      { name: 'label', type: 'string', required: true },
      { name: 'icon', type: 'string', default: 'pi pi-star' }
    ]
  },
  {
    id: 'image',
    name: 'Image',
    icon: 'pi pi-image',
    color: '#3b82f6',
    titleField: 'label',
    fields: [
      { name: 'label', type: 'string', required: true },
      { name: 'imageUrl', type: 'string', format: 'url' },
      { name: 'alt', type: 'string' }
    ]
  },
  {
    id: 'location',
    name: 'Location',
    icon: 'pi pi-map-marker',
    color: '#ef4444',
    titleField: 'name',
    fields: [
      { name: 'name', type: 'string', required: true },
      { name: 'address', type: 'string' },
      { name: 'latitude', type: 'number' },
      { name: 'longitude', type: 'number' }
    ]
  },
  {
    id: 'event',
    name: 'Event',
    icon: 'pi pi-calendar',
    color: '#06b6d4',
    titleField: 'name',
    fields: [
      { name: 'name', type: 'string', required: true },
      { name: 'date', type: 'string', format: 'date' },
      { name: 'description', type: 'text' }
    ]
  },
  {
    id: 'document',
    name: 'Document',
    icon: 'pi pi-file-edit',
    color: '#84cc16',
    titleField: 'title',
    fields: [
      { name: 'title', type: 'string', required: true },
      { name: 'content', type: 'text' },
      { name: 'author', type: 'string' },
      { name: 'created', type: 'string', format: 'date' }
    ]
  }
]

export const defaultEdgeTypes: EdgeTypeDefinition[] = [
  {
    id: 'default',
    name: 'Related To',
    directed: false,
    color: '#6b7280',
    style: 'solid'
  },
  {
    id: 'directed',
    name: 'Connects To',
    directed: true,
    color: '#3b82f6',
    style: 'solid'
  },
  {
    id: 'association',
    name: 'Associated With',
    directed: false,
    color: '#8b5cf6',
    style: 'dashed'
  },
  {
    id: 'hierarchy',
    name: 'Parent Of',
    directed: true,
    color: '#22c55e',
    style: 'solid'
  },
  {
    id: 'dependency',
    name: 'Depends On',
    directed: true,
    color: '#f59e0b',
    style: 'solid'
  },
  {
    id: 'reference',
    name: 'References',
    directed: true,
    color: '#64748b',
    style: 'dotted'
  }
]

/**
 * Get a node type by ID (from defaults)
 */
export function getDefaultNodeType(id: string): NodeTypeDefinition | undefined {
  return defaultNodeTypes.find(t => t.id === id)
}

/**
 * Get an edge type by ID (from defaults)
 */
export function getDefaultEdgeType(id: string): EdgeTypeDefinition | undefined {
  return defaultEdgeTypes.find(t => t.id === id)
}

/**
 * Merge custom types with defaults (custom types override defaults with same ID)
 */
export function mergeNodeTypes(customTypes: NodeTypeDefinition[]): NodeTypeDefinition[] {
  const typeMap = new Map<string, NodeTypeDefinition>()

  // Add defaults first
  for (const type of defaultNodeTypes) {
    typeMap.set(type.id, type)
  }

  // Override with custom types
  for (const type of customTypes) {
    typeMap.set(type.id, type)
  }

  return Array.from(typeMap.values())
}

/**
 * Merge custom edge types with defaults
 */
export function mergeEdgeTypes(customTypes: EdgeTypeDefinition[]): EdgeTypeDefinition[] {
  const typeMap = new Map<string, EdgeTypeDefinition>()

  // Add defaults first
  for (const type of defaultEdgeTypes) {
    typeMap.set(type.id, type)
  }

  // Override with custom types
  for (const type of customTypes) {
    typeMap.set(type.id, type)
  }

  return Array.from(typeMap.values())
}

/**
 * Get color for a node type
 */
export function getNodeTypeColor(typeId: string, customTypes: NodeTypeDefinition[] = []): string {
  const custom = customTypes.find(t => t.id === typeId)
  if (custom) return custom.color

  const defaultType = defaultNodeTypes.find(t => t.id === typeId)
  return defaultType?.color || '#6366f1'
}

/**
 * Get icon for a node type
 */
export function getNodeTypeIcon(typeId: string, customTypes: NodeTypeDefinition[] = []): string {
  const custom = customTypes.find(t => t.id === typeId)
  if (custom) return custom.icon

  const defaultType = defaultNodeTypes.find(t => t.id === typeId)
  return defaultType?.icon || 'pi pi-circle'
}
