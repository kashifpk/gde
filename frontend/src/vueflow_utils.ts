// Vue Flow conversion utilities for migrating from v-network-graph
import type { Node, Edge } from '@vue-flow/core'
import { GDENode } from './node_utils'

export interface VueFlowNode extends Node {
  id: string
  type: string
  position: { x: number; y: number }
  data: {
    gdeNode: GDENode
    label: string
    color: string
    displayType: string
    displayValue: string
  }
}

export interface VueFlowEdge extends Edge {
  id: string
  source: string
  target: string
  sourceHandle?: string | null
  targetHandle?: string | null
  data: {
    gdeNode: GDENode
    label: string
    color: string
  }
}

/**
 * Convert v-network-graph nodes to Vue Flow nodes
 */
export function convertNodesToVueFlow(
  nodes: Record<string, GDENode>,
  layouts: Record<string, { x: number; y: number }>
): VueFlowNode[] {
  return Object.keys(nodes).map((nodeId) => {
    const gdeNode = nodes[nodeId]
    const position = layouts[nodeId] || { x: 0, y: 0 }
    const nodeType = getNodeType(gdeNode)
    
    return {
      id: nodeId,
      type: nodeType,
      position,
      data: {
        gdeNode,
        label: gdeNode._meta?.label || gdeNode._id || nodeId,
        color: getNodeColor(gdeNode),
        displayType: gdeNode._meta?.display_type || 'text',
        displayValue: gdeNode._meta?.display_value || ''
      }
    }
  })
}

/**
 * Convert v-network-graph edges to Vue Flow edges
 */
export function convertEdgesToVueFlow(edges: Record<string, GDENode>): VueFlowEdge[] {
  return Object.keys(edges).map((edgeId) => {
    const gdeEdge = edges[edgeId]
    
    return {
      id: edgeId,
      source: gdeEdge.source || '',
      target: gdeEdge.target || '',
      sourceHandle: gdeEdge.sourceHandle || null,
      targetHandle: gdeEdge.targetHandle || null,
      type: gdeEdge.type || 'default',
      data: {
        gdeNode: gdeEdge,
        label: gdeEdge._meta.label || '',
        color: getEdgeColor(gdeEdge)
      }
    }
  })
}

/**
 * Convert Vue Flow nodes back to v-network-graph format
 */
export function convertVueFlowNodesToVNG(
  vueFlowNodes: VueFlowNode[]
): { nodes: Record<string, GDENode>; layouts: Record<string, { x: number; y: number }> } {
  const nodes: Record<string, GDENode> = {}
  const layouts: Record<string, { x: number; y: number }> = {}

  vueFlowNodes.forEach((node) => {
    nodes[node.id] = node.data.gdeNode
    layouts[node.id] = node.position
  })

  return { nodes, layouts }
}

/**
 * Convert Vue Flow edges back to v-network-graph format
 */
export function convertVueFlowEdgesToVNG(vueFlowEdges: VueFlowEdge[]): Record<string, GDENode> {
  const edges: Record<string, GDENode> = {}

  vueFlowEdges.forEach((edge) => {
    const gdeEdge = edge.data.gdeNode
    // Preserve the edge type in the GDE node
    if (edge.type && edge.type !== 'default') {
      gdeEdge.type = edge.type
    }
    // Preserve handle information
    if (edge.sourceHandle) {
      gdeEdge.sourceHandle = edge.sourceHandle
    }
    if (edge.targetHandle) {
      gdeEdge.targetHandle = edge.targetHandle
    }
    edges[edge.id] = gdeEdge
  })

  return edges
}

/**
 * Determine Vue Flow node type based on GDE node
 */
function getNodeType(gdeNode: GDENode): string {
  // Map GDE node types to Vue Flow node types
  const nodeType = gdeNode._meta?.node_type
  const displayType = gdeNode._meta?.display_type
  
  if (nodeType === 'person') return 'personNode'
  if (nodeType === 'organization') return 'organizationNode'
  if (displayType === 'icon') return 'iconNode'
  if (displayType === 'image') return 'imageNode'
  
  return 'defaultNode'
}

/**
 * Get node color from GDE node
 */
function getNodeColor(gdeNode: GDENode): string {
  if (gdeNode._meta?.display_type === 'color') {
    return gdeNode._meta?.display_value || '#1b1b1b'
  }
  return '#1b1b1b'
}

/**
 * Get edge color from GDE edge
 */
function getEdgeColor(gdeEdge: GDENode): string {
  if (gdeEdge._meta?.display_type === 'color') {
    return gdeEdge._meta?.display_value || 'white'
  }
  return 'white'
}

/**
 * Create a new Vue Flow node from position
 */
export function createNewVueFlowNode(
  position: { x: number; y: number },
  gdeNode: GDENode
): VueFlowNode {
  return {
    id: gdeNode._id,
    type: getNodeType(gdeNode),
    position,
    data: {
      gdeNode,
      label: gdeNode._meta.label || gdeNode._id,
      color: getNodeColor(gdeNode),
      displayType: gdeNode._meta.display_type || 'text',
      displayValue: gdeNode._meta.display_value || ''
    }
  }
}

/**
 * Create a new Vue Flow edge
 */
export function createNewVueFlowEdge(
  source: string,
  target: string,
  gdeEdge: GDENode
): VueFlowEdge {
  return {
    id: gdeEdge._id,
    source,
    target,
    sourceHandle: gdeEdge.sourceHandle || null,
    targetHandle: gdeEdge.targetHandle || null,
    type: gdeEdge.type || 'default',
    data: {
      gdeNode: gdeEdge,
      label: gdeEdge._meta.label || '',
      color: getEdgeColor(gdeEdge)
    }
  }
}