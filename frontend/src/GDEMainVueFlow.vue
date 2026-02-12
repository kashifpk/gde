<template>
  <div class="gde-app">
    <!-- Toolbar -->
    <Toolbar class="gde-toolbar">
      <template #start>
        <div class="flex align-items-center gap-2">
          <i class="pi pi-sitemap text-xl text-primary"></i>
          <span class="font-semibold text-lg">GDE</span>
          <Divider layout="vertical" />
          <FileMenu @file-opened="onFileOpened" @new-file="onNewFile" @before-save="onBeforeSave" />
        </div>
      </template>

      <template #center>
        <div class="flex align-items-center gap-2">
          <IconField>
            <InputIcon class="pi pi-search" />
            <InputText v-model="search" placeholder="Search nodes..." class="w-12rem" size="small" @keydown.enter.prevent="doSearch()" />
          </IconField>
        </div>
      </template>

      <template #end>
        <div class="flex align-items-center gap-2">
          <Button
            :icon="linkMode ? 'pi pi-link' : 'pi pi-minus'"
            :severity="linkMode ? 'warn' : 'secondary'"
            :label="linkMode ? 'Linking' : 'Link'"
            size="small"
            @click="linkMode = !linkMode"
          />
          <Divider layout="vertical" />
          <ThemeToggle />
          <Button
            icon="pi pi-bars"
            :severity="showRightPanel ? 'primary' : 'secondary'"
            text
            size="small"
            @click="showRightPanel = !showRightPanel"
            v-tooltip.bottom="'Toggle panel'"
          />
        </div>
      </template>
    </Toolbar>

    <!-- Main Content Area -->
    <div class="gde-content">
      <Splitter class="h-full" :gutterSize="4">
        <!-- Graph Canvas -->
        <SplitterPanel :size="showRightPanel ? 70 : 100" :minSize="40">
          <div
            class="graph-wrapper"
            ref="graphWrapper"
            @dblclick="onCanvasDoubleClick"
            @dragover.prevent="onDragOver"
            @drop.prevent="onDrop"
          >
            <VueFlow
              v-model:nodes="vueFlowNodes"
              v-model:edges="vueFlowEdges"
              :node-types="nodeComponentTypes"
              :default-viewport="{ zoom: 1 }"
              :min-zoom="0.1"
              :max-zoom="4"
              :zoom-on-double-click="false"
              :pan-on-drag="true"
              @node-click="onNodeClick"
              @edge-click="onEdgeClick"
              @node-double-click="onNodeDoubleClick"
              @edge-double-click="onEdgeDoubleClick"
              @pane-click="onPaneClick"
              @connect="onConnect"
              @nodes-change="onNodesChange"
              @edges-change="onEdgesChange"
              @pane-ready="onPaneReadyHandler"
            >
              <Background :pattern-color="backgroundPatternColor" :gap="20" />
              <MiniMap position="bottom-left" />
              <Controls position="bottom-left" :style="{ left: '10px', bottom: '120px' }" />
            </VueFlow>

            <!-- Floating action buttons -->
            <div class="graph-actions">
              <Button icon="pi pi-arrows-alt" size="small" severity="secondary" @click="handleFitView" v-tooltip.left="'Fit view'" />
            </div>
          </div>
        </SplitterPanel>

        <!-- Right Panel -->
        <SplitterPanel v-if="showRightPanel" :size="30" :minSize="20">
          <div class="right-panel">
            <Tabs v-model:value="activeTab">
              <TabList>
                <Tab value="details"><i class="pi pi-eye mr-2"></i>Details</Tab>
                <Tab value="database"><i class="pi pi-database mr-2"></i>Database</Tab>
                <Tab value="nodes"><i class="pi pi-sitemap mr-2"></i>Nodes</Tab>
                <Tab value="fields"><i class="pi pi-list mr-2"></i>Fields</Tab>
              </TabList>

              <TabPanels>
                <!-- Details Tab -->
                <TabPanel value="details">
                  <DetailPanel
                    :selected-node="selectedNode"
                    :selected-edge="selectedEdge"
                    :node-type-def="selectedNodeType"
                    :edge-type-def="selectedEdgeType"
                    :nodes="vueFlowNodes"
                    @edit="onDetailEdit"
                  />
                </TabPanel>

                <!-- Database Tab -->
                <TabPanel value="database">
                  <DatabaseBrowser />
                </TabPanel>

                <!-- Nodes Tab -->
                <TabPanel value="nodes">
                  <NodeTypeManager />
                </TabPanel>

                <!-- Fields Tab -->
                <TabPanel value="fields">
                  <FieldManager />
                </TabPanel>
              </TabPanels>
            </Tabs>
          </div>
        </SplitterPanel>
      </Splitter>
    </div>

    <!-- Status Bar -->
    <div class="gde-statusbar">
      <span :class="{ 'text-red-500': hasError }">{{ statusMessage }}</span>
      <span class="ml-auto text-sm opacity-60">
        Nodes: {{ vueFlowNodes.length }} | Edges: {{ vueFlowEdges.length }}
      </span>
    </div>

    <!-- Node Editor Dialog -->
    <Dialog
      v-model:visible="displayEditorModal"
      :header="currentNodeType === 'edge' ? 'Edit Edge' : 'Edit Node'"
      modal
      :style="{ width: '40rem', maxWidth: '90vw' }"
      :dismissableMask="true"
    >
      <NodeEditor
        :mode="editorMode"
        :node-type="currentNodeType"
        v-model="nodeObj"
        @cancel="displayEditorModal = false"
        @save="nodeEditorUpdated()"
      />
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, markRaw } from "vue";
import { VueFlow, useVueFlow } from '@vue-flow/core'
import { Background } from '@vue-flow/background'
import { MiniMap } from '@vue-flow/minimap'
import { Controls } from '@vue-flow/controls'
import '@vue-flow/core/dist/style.css'
import '@vue-flow/core/dist/theme-default.css'
import '@vue-flow/controls/dist/style.css'
import '@vue-flow/minimap/dist/style.css'

import Tabs from 'primevue/tabs'
import TabList from 'primevue/tablist'
import Tab from 'primevue/tab'
import TabPanels from 'primevue/tabpanels'
import TabPanel from 'primevue/tabpanel'

import { useActiveElement, useMagicKeys, whenever } from '@vueuse/core'
import { logicAnd } from '@vueuse/math'

import { useAppStore } from "./stores/app";
import type { NodeData, EdgeData, NodeTypeDefinition, EdgeTypeDefinition } from './services/fileService'

import FileMenu from "./components/FileMenu.vue";
import NodeEditor from "./components/NodeEditor.vue";
import ThemeToggle from "./components/ThemeToggle.vue";
import DatabaseBrowser from "./components/DatabaseBrowser.vue";
import NodeTypeManager from "./components/NodeTypeManager.vue";
import FieldManager from "./components/FieldManager.vue";
import DetailPanel from "./components/DetailPanel.vue";

// Import node components
import DefaultNode from './components/nodes/DefaultNode.vue'
import PersonNode from './components/nodes/PersonNode.vue'
import OrganizationNode from './components/nodes/OrganizationNode.vue'
import IconNode from './components/nodes/IconNode.vue'
import ImageNode from './components/nodes/ImageNode.vue'
import GeneralNode from './components/nodes/GeneralNode.vue'
import TitledNode from './components/nodes/TitledNode.vue'

// Node type registry for Vue Flow
const nodeComponentTypes = {
  default: markRaw(DefaultNode),
  person: markRaw(PersonNode),
  organization: markRaw(OrganizationNode),
  icon: markRaw(IconNode),
  image: markRaw(ImageNode),
  general: markRaw(GeneralNode),
  titled: markRaw(TitledNode),
}

// App store
const appStore = useAppStore()

// Vue Flow instance
const { fitView, screenToFlowCoordinate, setViewport, getViewport } = useVueFlow()

// UI State
const showRightPanel = ref(true)
const activeTab = ref('details')
const linkMode = ref(false)
const search = ref("")
const statusMessage = ref("Ready")
const hasError = ref(false)

// Graph State (local Vue Flow representation)
const vueFlowNodes = ref<any[]>([])
const vueFlowEdges = ref<any[]>([])

// Refs
const graphWrapper = ref<HTMLElement | null>(null)

// Editor State
const displayEditorModal = ref(false)
const editorMode = ref<"new" | "update">("new")
const currentNodeType = ref("default")
const nodeObj = ref<Record<string, unknown>>({})

// Selection State
const selectedNodeId = ref<string | null>(null)
const selectedEdgeId = ref<string | null>(null)

const selectedNode = computed(() =>
  selectedNodeId.value ? vueFlowNodes.value.find(n => n.id === selectedNodeId.value) ?? null : null
)
const selectedEdge = computed(() =>
  selectedEdgeId.value ? vueFlowEdges.value.find(e => e.id === selectedEdgeId.value) ?? null : null
)
const selectedNodeType = computed<NodeTypeDefinition | null>(() =>
  selectedNode.value ? appStore.nodeTypesMap[selectedNode.value.type || 'default'] ?? null : null
)
const selectedEdgeType = computed<EdgeTypeDefinition | null>(() => {
  if (!selectedEdge.value) return null
  return appStore.edgeTypes.find(et => et.id === (selectedEdge.value!.type || 'default')) ?? null
})

// Computed
const backgroundPatternColor = computed(() => {
  return document.documentElement.classList.contains('gde-dark')
    ? 'rgba(255, 255, 255, 0.1)'
    : 'rgba(0, 0, 0, 0.1)'
})

// Methods
function setStatus(msg: string, isError = false) {
  statusMessage.value = msg
  hasError.value = isError
}

function handleFitView() {
  fitView({ padding: 0.2 })
}

function onPaneReadyHandler() {
  fitView({ padding: 0.2 })
}

/**
 * Get the label for a node based on its type's titleField
 */
function getNodeLabel(node: NodeData): string {
  const nodeType = appStore.nodeTypesMap[node.type || 'default']
  if (nodeType?.titleField && node.data[nodeType.titleField]) {
    return String(node.data[nodeType.titleField])
  }
  // Fallback chain: label -> name -> id
  return String(node.data.label || node.data.name || node.id)
}

/**
 * Convert store nodes to Vue Flow format
 */
function loadNodesFromStore() {
  const storeNodes = appStore.nodes
  const positions = appStore.layout.positions

  vueFlowNodes.value = storeNodes.map((node: NodeData) => {
    const position = positions[node.id] || { x: 0, y: 0 }
    return {
      id: node.id,
      type: node.type || 'default',
      position,
      data: {
        ...node.data,
        label: getNodeLabel(node),
        color: appStore.getTypeColor(node.type || 'default')
      }
    }
  })
}

/**
 * Convert store edges to Vue Flow format
 */
function loadEdgesFromStore() {
  const storeEdges = appStore.edges

  vueFlowEdges.value = storeEdges.map((edge: EdgeData) => {
    const data = { ...(edge.data || {}) }
    const label = data.label as string | undefined
    delete data.label
    return {
      id: edge.id,
      source: edge.source,
      target: edge.target,
      sourceHandle: edge.sourceHandle || null,
      targetHandle: edge.targetHandle || null,
      type: edge.type || 'default',
      label: label || undefined,
      data
    }
  })
}

/**
 * Save Vue Flow nodes back to store
 */
function saveNodesToStore() {
  const nodes: NodeData[] = vueFlowNodes.value.map(vfNode => ({
    id: vfNode.id,
    type: vfNode.type || 'default',
    data: { ...vfNode.data }
  }))

  const positions: Record<string, { x: number; y: number }> = {}
  for (const vfNode of vueFlowNodes.value) {
    positions[vfNode.id] = { x: vfNode.position.x, y: vfNode.position.y }
  }

  appStore.setNodes(nodes)
  appStore.currentFile!.layout.positions = positions

  // Also save the current viewport
  const currentViewport = getViewport()
  appStore.currentFile!.layout.viewport = {
    x: currentViewport.x,
    y: currentViewport.y,
    zoom: currentViewport.zoom
  }
}

/**
 * Save Vue Flow edges back to store
 */
function saveEdgesToStore() {
  const edges: EdgeData[] = vueFlowEdges.value.map(vfEdge => {
    const data = { ...(vfEdge.data || {}) }
    // Persist label into data so it survives save/load round-trip
    if (vfEdge.label) {
      data.label = vfEdge.label
    }
    return {
      id: vfEdge.id,
      type: vfEdge.type || 'default',
      source: vfEdge.source,
      target: vfEdge.target,
      sourceHandle: vfEdge.sourceHandle,
      targetHandle: vfEdge.targetHandle,
      data
    }
  })

  appStore.setEdges(edges)
}

/**
 * Sync Vue Flow state to store before saving
 */
function onBeforeSave() {
  saveNodesToStore()
  saveEdgesToStore()
}

/**
 * Handle file opened event
 */
function onFileOpened() {
  selectedNodeId.value = null
  selectedEdgeId.value = null
  loadNodesFromStore()
  loadEdgesFromStore()
  setStatus(`Opened "${appStore.fileName}"`)

  // Restore saved viewport instead of fitting to view
  const savedViewport = appStore.layout.viewport
  if (savedViewport && (savedViewport.x !== 0 || savedViewport.y !== 0 || savedViewport.zoom !== 1)) {
    setTimeout(() => {
      setViewport(savedViewport, { duration: 0 })
    }, 100)
  } else {
    // If no saved viewport, fit to view
    setTimeout(() => handleFitView(), 100)
  }
}

/**
 * Handle new file event
 */
function onNewFile() {
  selectedNodeId.value = null
  selectedEdgeId.value = null
  vueFlowNodes.value = []
  vueFlowEdges.value = []
  setStatus("New graph created")
}

/**
 * Search nodes
 */
function doSearch() {
  if (!search.value.trim()) return

  const searchLower = search.value.toLowerCase()
  const found = vueFlowNodes.value.find(n =>
    n.id.toLowerCase().includes(searchLower) ||
    (n.data.label && n.data.label.toLowerCase().includes(searchLower)) ||
    (n.data.name && n.data.name.toLowerCase().includes(searchLower))
  )

  if (found) {
    selectedNodeId.value = found.id
    selectedEdgeId.value = null
    activeTab.value = 'details'
    fitView({ nodes: [found.id], padding: 0.5, duration: 300 })
    setStatus(`Found: ${found.data.label || found.id}`)
  } else {
    setStatus(`Not found: ${search.value}`, true)
  }
}

// Node/Edge click handlers
let lastClickedNodeId: string | null = null

function onNodeClick(event: any) {
  if (linkMode.value && lastClickedNodeId && lastClickedNodeId !== event.node.id) {
    // Create edge between nodes
    const newEdge = createNewEdge(lastClickedNodeId, event.node.id)
    vueFlowEdges.value.push(newEdge)
    saveEdgesToStore()
    lastClickedNodeId = null
    linkMode.value = false
    setStatus("Edge created")
  } else if (linkMode.value) {
    lastClickedNodeId = event.node.id
    setStatus(`Select target node for edge from ${event.node.id}`)
  } else {
    selectedNodeId.value = event.node.id
    selectedEdgeId.value = null
    activeTab.value = 'details'
  }
}

function onEdgeClick(event: any) {
  selectedEdgeId.value = event.edge.id
  selectedNodeId.value = null
  activeTab.value = 'details'
}

function onNodeDoubleClick(event: any) {
  const vfNode = vueFlowNodes.value.find(n => n.id === event.node.id)
  if (vfNode) {
    nodeObj.value = { id: vfNode.id, ...vfNode.data }
    currentNodeType.value = vfNode.type || 'default'
    editorMode.value = "update"
    displayEditorModal.value = true
  }
}

function onEdgeDoubleClick(event: any) {
  const vfEdge = vueFlowEdges.value.find(e => e.id === event.edge.id)
  if (vfEdge) {
    nodeObj.value = { id: vfEdge.id, ...vfEdge.data, label: vfEdge.label || '', type: vfEdge.type || 'default' }
    currentNodeType.value = 'edge'
    editorMode.value = "update"
    displayEditorModal.value = true
  }
}

function onPaneClick(_event: any) {
  lastClickedNodeId = null
  selectedNodeId.value = null
  selectedEdgeId.value = null
}

function onCanvasDoubleClick(event: MouseEvent) {
  // Only create node if clicking on the pane (not on a node or edge)
  const target = event.target as HTMLElement
  if (!target.closest('.vue-flow__node') && !target.closest('.vue-flow__edge')) {
    // Convert screen coordinates to flow coordinates
    const position = screenToFlowCoordinate({
      x: event.clientX,
      y: event.clientY
    })

    const newNode = createNewNode('default', position)
    vueFlowNodes.value.push(newNode)
    saveNodesToStore()

    nodeObj.value = { id: newNode.id, ...newNode.data }
    currentNodeType.value = 'default'
    editorMode.value = "new"
    displayEditorModal.value = true

    setStatus("Node created - edit and save")
  }
}

function onConnect(params: any) {
  const newEdge = createNewEdge(
    params.source,
    params.target,
    params.sourceHandle,
    params.targetHandle
  )
  vueFlowEdges.value.push(newEdge)
  saveEdgesToStore()
  setStatus("Edge connected")
}

function onNodesChange(changes: any[]) {
  // Handle node position changes
  for (const change of changes) {
    if (change.type === 'position' && change.position && change.dragging === false) {
      appStore.setNodePosition(change.id, {
        x: change.position.x,
        y: change.position.y
      })
    }
  }
}

function onEdgesChange(_changes: any[]) {
  // Handle edge changes
}

// Drag and drop handlers
function onDragOver(event: DragEvent) {
  if (event.dataTransfer) {
    event.dataTransfer.dropEffect = 'move'
  }
}

function onDrop(event: DragEvent) {
  const data = event.dataTransfer?.getData('application/gde-node-type')
  if (!data) return

  const { type, label } = JSON.parse(data)

  // Get the position where the node was dropped
  const position = screenToFlowCoordinate({
    x: event.clientX,
    y: event.clientY
  })

  const newNode = createNewNode(type, position, { label: label || 'New Node' })
  vueFlowNodes.value.push(newNode)
  saveNodesToStore()

  setStatus(`Created ${label || type} node`)
}

/**
 * Create a new Vue Flow node
 */
function createNewNode(
  type: string,
  position: { x: number; y: number },
  data: Record<string, unknown> = {}
): any {
  const id = `node_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`

  return {
    id,
    type,
    position,
    data: {
      label: 'New Node',
      color: appStore.getTypeColor(type),
      ...data
    }
  }
}

/**
 * Create a new Vue Flow edge
 */
function createNewEdge(
  source: string,
  target: string,
  sourceHandle?: string | null,
  targetHandle?: string | null
): any {
  const id = `edge_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`

  return {
    id,
    source,
    target,
    sourceHandle: sourceHandle || null,
    targetHandle: targetHandle || null,
    type: 'default',
    data: {}
  }
}

function onDetailEdit() {
  if (selectedNode.value) {
    const vfNode = selectedNode.value
    nodeObj.value = { id: vfNode.id, ...vfNode.data }
    currentNodeType.value = vfNode.type || 'default'
    editorMode.value = "update"
    displayEditorModal.value = true
  } else if (selectedEdge.value) {
    const vfEdge = selectedEdge.value
    nodeObj.value = { id: vfEdge.id, ...vfEdge.data, label: vfEdge.label || '', type: vfEdge.type || 'default' }
    currentNodeType.value = 'edge'
    editorMode.value = "update"
    displayEditorModal.value = true
  }
}

function nodeEditorUpdated() {
  displayEditorModal.value = false

  const nodeId = nodeObj.value.id as string
  if (nodeId) {
    if (currentNodeType.value === 'edge') {
      // Update edge
      const vfEdge = vueFlowEdges.value.find(e => e.id === nodeId)
      if (vfEdge) {
        const edgeData = { ...nodeObj.value }
        delete edgeData.id
        // Extract Vue Flow top-level properties from data
        if (edgeData.type) {
          vfEdge.type = edgeData.type as string
          delete edgeData.type
        }
        vfEdge.label = (edgeData.label as string) || undefined
        delete edgeData.label
        vfEdge.data = edgeData
        vueFlowEdges.value = [...vueFlowEdges.value]
        saveEdgesToStore()
      }
    } else {
      // Update node
      const vfNode = vueFlowNodes.value.find(n => n.id === nodeId)
      if (vfNode) {
        const nodeType = nodeObj.value.node_type as string || currentNodeType.value
        vfNode.type = nodeType
        vfNode.data = {
          ...nodeObj.value,
          color: appStore.getTypeColor(nodeType)
        }
        delete vfNode.data.id
        // Recalculate label from titleField
        const typeDef = appStore.nodeTypesMap[nodeType]
        if (typeDef?.titleField && vfNode.data[typeDef.titleField]) {
          vfNode.data.label = String(vfNode.data[typeDef.titleField])
        }
        vueFlowNodes.value = [...vueFlowNodes.value]
        saveNodesToStore()
      }
    }
  }

  setStatus("Updated")
}

// Keyboard shortcuts
const activeElement = useActiveElement()
const notUsingInput = computed(() =>
  activeElement.value?.tagName !== 'INPUT' &&
  activeElement.value?.tagName !== 'TEXTAREA'
)

const { Delete, Backspace } = useMagicKeys()

function deleteSelected() {
  if (selectedNodeId.value) {
    const nodeId = selectedNodeId.value
    vueFlowNodes.value = vueFlowNodes.value.filter(n => n.id !== nodeId)
    vueFlowEdges.value = vueFlowEdges.value.filter(e => e.source !== nodeId && e.target !== nodeId)
    selectedNodeId.value = null
    saveNodesToStore()
    saveEdgesToStore()
    setStatus("Node deleted")
  } else if (selectedEdgeId.value) {
    const edgeId = selectedEdgeId.value
    vueFlowEdges.value = vueFlowEdges.value.filter(e => e.id !== edgeId)
    selectedEdgeId.value = null
    saveEdgesToStore()
    setStatus("Edge deleted")
  }
}

whenever(logicAnd(Delete, notUsingInput), deleteSelected)
whenever(logicAnd(Backspace, notUsingInput), deleteSelected)

// Note: We no longer use a deep watch on currentFile because it would trigger
// on every position change and cause unwanted reloads. Instead, we explicitly
// call loadNodesFromStore/loadEdgesFromStore when needed (file open, new file).

// Lifecycle
onMounted(async () => {
  // Initialize with a new empty file
  appStore.init()
  setStatus("Ready")
})
</script>

<style>
/* GDE node/edge theme variables */
:root {
  --gde-label-bg: rgba(255, 255, 255, 0.88);
  --gde-label-color: #333;
  --gde-node-bg: #f5f5f5;
  --gde-node-bg-elevated: #e8e8e8;
  --gde-node-text: #333;
  --gde-node-text-muted: #666;
  --gde-node-border: #bbb;
  --gde-handle-bg: #999;
  --gde-handle-border: #777;
}

:root.gde-dark {
  --gde-label-bg: rgba(0, 0, 0, 0.72);
  --gde-label-color: #eee;
  --gde-node-bg: #2a2a2a;
  --gde-node-bg-elevated: #404040;
  --gde-node-text: #ddd;
  --gde-node-text-muted: #999;
  --gde-node-border: #555;
  --gde-handle-bg: #555;
  --gde-handle-border: #333;
}

/* Global app layout */
.gde-app {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: var(--p-content-background);
  color: var(--p-text-color);
}

/* Toolbar */
.gde-toolbar {
  flex-shrink: 0;
  border-bottom: 1px solid var(--p-content-border-color);
  padding: 0.5rem 1rem;
  background: var(--p-content-background);
}

/* Main content */
.gde-content {
  flex: 1;
  overflow: hidden;
}

/* Graph wrapper */
.graph-wrapper {
  height: 100%;
  position: relative;
  background: var(--p-content-background);
}

.graph-actions {
  position: absolute;
  top: 10px;
  left: 10px;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

/* Right panel */
.right-panel {
  height: 100%;
  background: var(--p-content-background);
  border-left: 1px solid var(--p-content-border-color);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.right-panel :deep(.p-tabs) {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.right-panel :deep(.p-tabpanels) {
  flex: 1;
  overflow: hidden;
  background: var(--p-content-background);
}

.right-panel :deep(.p-tabpanel) {
  height: 100%;
  overflow-y: auto;
  padding: 1rem;
  background: var(--p-content-background);
}

/* Status bar */
.gde-statusbar {
  flex-shrink: 0;
  height: 28px;
  padding: 0 1rem;
  display: flex;
  align-items: center;
  font-size: 0.8rem;
  background: var(--p-content-background);
  border-top: 1px solid var(--p-content-border-color);
}

/* Vue Flow theming */
.vue-flow {
  height: 100%;
  background: var(--p-content-background);
}

.vue-flow__node {
  cursor: pointer;
}

.vue-flow__edge-path {
  stroke: var(--p-text-muted-color);
  stroke-width: 2;
}

.vue-flow__edge.selected .vue-flow__edge-path {
  stroke: var(--p-primary-color);
  stroke-width: 3;
}

.vue-flow__edge-textbg {
  fill: var(--gde-label-bg);
}

.vue-flow__edge-text {
  fill: var(--gde-label-color);
}

/* Vue Flow controls */
.vue-flow__controls {
  background: var(--p-content-background);
  border: 1px solid var(--p-content-border-color);
  border-radius: 6px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.vue-flow__controls button {
  background: var(--p-content-background);
  color: var(--p-text-color);
  border-color: var(--p-content-border-color);
}

.vue-flow__controls button:hover {
  background: var(--p-highlight-background);
}

.vue-flow__controls button svg {
  fill: var(--p-text-color);
}

/* Vue Flow minimap */
.vue-flow__minimap {
  background: var(--p-content-background);
  border: 1px solid var(--p-content-border-color);
  border-radius: 6px;
}

.vue-flow__minimap-mask {
  fill: var(--p-primary-color);
  fill-opacity: 0.15;
}

/* Splitter styling */
.p-splitter {
  border: none;
  background: transparent;
}

.p-splitter-gutter {
  background: var(--p-content-border-color);
}

.p-splitter-gutter:hover {
  background: var(--p-primary-color);
}

/* Ensure splitter panels inherit background */
.p-splitter-panel {
  background: var(--p-content-background);
}

/* Dark mode explicit overrides */
:root.gde-dark .gde-app,
:root.gde-dark .gde-toolbar,
:root.gde-dark .graph-wrapper,
:root.gde-dark .right-panel,
:root.gde-dark .gde-statusbar,
:root.gde-dark .vue-flow,
:root.gde-dark .vue-flow__controls,
:root.gde-dark .vue-flow__controls button,
:root.gde-dark .vue-flow__minimap,
:root.gde-dark .p-splitter-panel,
:root.gde-dark .right-panel :deep(.p-tabpanels),
:root.gde-dark .right-panel :deep(.p-tabpanel) {
  background: #1f1f1f;
}

:root.gde-dark .gde-toolbar,
:root.gde-dark .gde-statusbar,
:root.gde-dark .right-panel,
:root.gde-dark .vue-flow__controls,
:root.gde-dark .vue-flow__minimap {
  border-color: #383838;
}

:root.gde-dark .p-splitter-gutter {
  background: #383838;
}

/* Vue Flow node overrides - remove default white background */
:root.gde-dark .vue-flow__node,
:root.gde-dark .vue-flow__node-default,
:root.gde-dark .vue-flow__node-input,
:root.gde-dark .vue-flow__node-output,
.vue-flow__node,
.vue-flow__node-default,
.vue-flow__node-input,
.vue-flow__node-output {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  padding: 0 !important;
}
</style>
