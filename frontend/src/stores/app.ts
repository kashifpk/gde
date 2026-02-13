/**
 * Main Application Store for GDE 2.0
 *
 * Manages file state, node/edge types, and application settings.
 * Graph data is stored in files using the browser's File System Access API.
 * Global types are persisted on the backend as a JSON file.
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
  fileService,
  createNewFile,
  type GDEFile,
  type NodeTypeDefinition,
  type EdgeTypeDefinition,
  type NodeData,
  type EdgeData,
  type Layout,
  type PresentationConfig
} from '../services/fileService'
import {
  defaultNodeTypes,
  defaultEdgeTypes,
  mergeNodeTypes,
  mergeEdgeTypes,
  getNodeTypeColor,
  getNodeTypeIcon
} from '../defaultTypes'
import { adapterApi } from '../services/adapters'

export const useAppStore = defineStore('gde', () => {
  // File state
  const currentFile = ref<GDEFile | null>(null)
  const fileHandle = ref<FileSystemFileHandle | null>(null)
  const isDirty = ref(false)

  // Global types (persisted via backend API → data/global-types.json)
  const globalNodeTypes = ref<NodeTypeDefinition[]>([])
  const globalEdgeTypes = ref<EdgeTypeDefinition[]>([])

  async function loadGlobalTypes() {
    try {
      const data = await adapterApi.getGlobalTypes()
      globalNodeTypes.value = (data.nodeTypes || []) as NodeTypeDefinition[]
      globalEdgeTypes.value = (data.edgeTypes || []) as EdgeTypeDefinition[]
    } catch (e) {
      // Backend may be unavailable — global types just stay empty
      console.warn('Could not load global types from backend:', e)
    }
  }

  async function saveGlobalTypesToBackend() {
    try {
      await adapterApi.saveGlobalTypes({
        nodeTypes: globalNodeTypes.value as unknown as Record<string, unknown>[],
        edgeTypes: globalEdgeTypes.value as unknown as Record<string, unknown>[],
      })
    } catch (e) {
      console.error('Failed to save global types to backend:', e)
    }
  }

  // Computed: merged node types (defaults + global + file custom types)
  const nodeTypes = computed<NodeTypeDefinition[]>(() => {
    const fileTypes = currentFile.value?.nodeTypes || []
    return mergeNodeTypes(fileTypes, globalNodeTypes.value)
  })

  // Computed: merged edge types (defaults + global + file custom types)
  const edgeTypes = computed<EdgeTypeDefinition[]>(() => {
    const fileTypes = currentFile.value?.edgeTypes || []
    return mergeEdgeTypes(fileTypes, globalEdgeTypes.value)
  })

  // Computed: node types as a map for quick lookup
  const nodeTypesMap = computed<Record<string, NodeTypeDefinition>>(() => {
    const map: Record<string, NodeTypeDefinition> = {}
    for (const type of nodeTypes.value) {
      map[type.id] = type
    }
    return map
  })

  // Computed: file name
  const fileName = computed(() => currentFile.value?.gde.name || 'Untitled')

  // Computed: nodes from current file
  const nodes = computed<NodeData[]>(() => currentFile.value?.nodes || [])

  // Computed: edges from current file
  const edges = computed<EdgeData[]>(() => currentFile.value?.edges || [])

  // Computed: layout from current file
  const layout = computed<Layout>(() =>
    currentFile.value?.layout || { viewport: { x: 0, y: 0, zoom: 1 }, positions: {} }
  )

  // Computed: presentation config from current file
  const presentation = computed(() => currentFile.value?.presentation ?? null)

  /**
   * Create a new empty file
   */
  function newFile(name = 'Untitled') {
    currentFile.value = createNewFile(name)
    fileHandle.value = null
    fileService.clearCurrentFileHandle()
    isDirty.value = false
  }

  /**
   * Open a file from disk
   */
  async function openFile() {
    try {
      const result = await fileService.openFile()
      currentFile.value = result.file
      fileHandle.value = result.handle
      isDirty.value = false
      return result.file
    } catch (error: unknown) {
      // User cancelled or error
      if (error instanceof Error && error.name !== 'AbortError') {
        console.error('Failed to open file:', error)
        throw error
      }
      return null
    }
  }

  /**
   * Save current file to disk
   */
  async function saveFile() {
    if (!currentFile.value) return

    try {
      const handle = await fileService.saveFile(currentFile.value, fileHandle.value)
      if (handle) {
        fileHandle.value = handle
      }
      isDirty.value = false
    } catch (error: unknown) {
      if (error instanceof Error && error.name !== 'AbortError') {
        console.error('Failed to save file:', error)
        throw error
      }
    }
  }

  /**
   * Save current file with a new name
   */
  async function saveFileAs() {
    if (!currentFile.value) return

    try {
      const handle = await fileService.saveFileAs(currentFile.value)
      if (handle) {
        fileHandle.value = handle
      }
      isDirty.value = false
    } catch (error: unknown) {
      if (error instanceof Error && error.name !== 'AbortError') {
        console.error('Failed to save file:', error)
        throw error
      }
    }
  }

  /**
   * Mark the file as having unsaved changes
   */
  function markDirty() {
    isDirty.value = true
  }

  /**
   * Update file name
   */
  function setFileName(name: string) {
    if (currentFile.value) {
      currentFile.value.gde.name = name
      markDirty()
    }
  }

  /**
   * Update nodes in current file
   */
  function setNodes(newNodes: NodeData[]) {
    if (currentFile.value) {
      currentFile.value.nodes = newNodes
      markDirty()
    }
  }

  /**
   * Update edges in current file
   */
  function setEdges(newEdges: EdgeData[]) {
    if (currentFile.value) {
      currentFile.value.edges = newEdges
      markDirty()
    }
  }

  /**
   * Update layout in current file
   */
  function setLayout(newLayout: Layout) {
    if (currentFile.value) {
      currentFile.value.layout = newLayout
      markDirty()
    }
  }

  /**
   * Update node position in layout
   */
  function setNodePosition(nodeId: string, position: { x: number; y: number }) {
    if (currentFile.value) {
      currentFile.value.layout.positions[nodeId] = position
      markDirty()
    }
  }

  /**
   * Update viewport in layout
   */
  function setViewport(viewport: { x: number; y: number; zoom: number }) {
    if (currentFile.value) {
      currentFile.value.layout.viewport = viewport
      // Don't mark dirty for viewport changes (too frequent)
    }
  }

  /**
   * Add a custom node type to the file
   */
  function addNodeType(type: NodeTypeDefinition) {
    if (currentFile.value) {
      const existing = currentFile.value.nodeTypes.findIndex(t => t.id === type.id)
      if (existing >= 0) {
        currentFile.value.nodeTypes[existing] = type
      } else {
        currentFile.value.nodeTypes.push(type)
      }
      markDirty()
    }
  }

  /**
   * Remove a custom node type from the file
   */
  function removeNodeType(typeId: string) {
    if (currentFile.value) {
      currentFile.value.nodeTypes = currentFile.value.nodeTypes.filter(t => t.id !== typeId)
      markDirty()
    }
  }

  /**
   * Add a custom edge type to the file
   */
  function addEdgeType(type: EdgeTypeDefinition) {
    if (currentFile.value) {
      const existing = currentFile.value.edgeTypes.findIndex(t => t.id === type.id)
      if (existing >= 0) {
        currentFile.value.edgeTypes[existing] = type
      } else {
        currentFile.value.edgeTypes.push(type)
      }
      markDirty()
    }
  }

  /**
   * Remove a custom edge type from the file
   */
  function removeEdgeType(typeId: string) {
    if (currentFile.value) {
      currentFile.value.edgeTypes = currentFile.value.edgeTypes.filter(t => t.id !== typeId)
      markDirty()
    }
  }

  // Global type management (persisted via backend)
  async function addGlobalNodeType(type: NodeTypeDefinition) {
    const idx = globalNodeTypes.value.findIndex(t => t.id === type.id)
    if (idx >= 0) {
      globalNodeTypes.value[idx] = type
    } else {
      globalNodeTypes.value.push(type)
    }
    await saveGlobalTypesToBackend()
  }

  async function removeGlobalNodeType(typeId: string) {
    globalNodeTypes.value = globalNodeTypes.value.filter(t => t.id !== typeId)
    await saveGlobalTypesToBackend()
  }

  async function addGlobalEdgeType(type: EdgeTypeDefinition) {
    const idx = globalEdgeTypes.value.findIndex(t => t.id === type.id)
    if (idx >= 0) {
      globalEdgeTypes.value[idx] = type
    } else {
      globalEdgeTypes.value.push(type)
    }
    await saveGlobalTypesToBackend()
  }

  async function removeGlobalEdgeType(typeId: string) {
    globalEdgeTypes.value = globalEdgeTypes.value.filter(t => t.id !== typeId)
    await saveGlobalTypesToBackend()
  }

  /**
   * Get color for a node type
   */
  function getTypeColor(typeId: string): string {
    const merged = nodeTypesMap.value[typeId]
    if (merged) return merged.color
    return getNodeTypeColor(typeId, currentFile.value?.nodeTypes || [])
  }

  /**
   * Get icon for a node type
   */
  function getTypeIcon(typeId: string): string {
    const merged = nodeTypesMap.value[typeId]
    if (merged) return merged.icon
    return getNodeTypeIcon(typeId, currentFile.value?.nodeTypes || [])
  }

  /**
   * Set or clear presentation config
   */
  function setPresentation(config: PresentationConfig | null) {
    if (!currentFile.value) return
    if (config) {
      currentFile.value.presentation = config
    } else {
      delete currentFile.value.presentation
    }
    markDirty()
  }

  function setStartNode(nodeId: string, level = 0) {
    setPresentation({ startNode: nodeId, expansionLevel: level })
  }

  function setExpansionLevel(level: number) {
    if (currentFile.value?.presentation) {
      currentFile.value.presentation.expansionLevel = level
      markDirty()
    }
  }

  function clearPresentation() {
    setPresentation(null)
  }

  /**
   * Initialize the store (create a new empty file, load global types)
   */
  function init() {
    if (!currentFile.value) {
      newFile()
    }
    loadGlobalTypes()
  }

  return {
    // State
    currentFile,
    fileHandle,
    isDirty,
    globalNodeTypes,
    globalEdgeTypes,

    // Computed
    nodeTypes,
    edgeTypes,
    nodeTypesMap,
    fileName,
    nodes,
    edges,
    layout,
    presentation,

    // File actions
    newFile,
    openFile,
    saveFile,
    saveFileAs,
    markDirty,
    setFileName,

    // Data actions
    setNodes,
    setEdges,
    setLayout,
    setNodePosition,
    setViewport,

    // Presentation
    setPresentation,
    setStartNode,
    setExpansionLevel,
    clearPresentation,

    // Type management (file-level)
    addNodeType,
    removeNodeType,
    addEdgeType,
    removeEdgeType,

    // Global type management (backend-persisted)
    loadGlobalTypes,
    addGlobalNodeType,
    removeGlobalNodeType,
    addGlobalEdgeType,
    removeGlobalEdgeType,

    getTypeColor,
    getTypeIcon,

    // Initialization
    init
  }
})
