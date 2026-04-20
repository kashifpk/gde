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

          <template v-if="appStore.presentation">
            <Divider layout="vertical" />
            <i class="pi pi-flag text-primary"></i>
            <span class="text-sm font-medium" style="max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">{{ presentationStartNodeLabel }}</span>
            <span class="text-sm opacity-60">Level:</span>
            <Button icon="pi pi-minus" size="small" text severity="secondary" @click="onPresentationLevelChange(presentationLevel - 1)" :disabled="presentationLevel <= 0" />
            <span class="text-sm font-semibold" style="min-width: 1.5rem; text-align: center;">{{ presentationLevel }}</span>
            <Button icon="pi pi-plus" size="small" text severity="secondary" @click="onPresentationLevelChange(presentationLevel + 1)" />
            <Button label="Reset" size="small" text severity="secondary" @click="onPresentationReset" v-tooltip.bottom="'Reset to configured level'" />
            <Button label="Show All" size="small" text severity="warn" @click="onPresentationShowAll" v-tooltip.bottom="'Exit presentation mode'" />
          </template>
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
          <Button
            icon="pi pi-code"
            :severity="showQueryDialog ? 'primary' : 'secondary'"
            text
            size="small"
            @click="showQueryDialog = !showQueryDialog"
            v-tooltip.bottom="'Query'"
          />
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
              :default-edge-options="{ markerEnd: MarkerType.ArrowClosed }"
              @node-click="onNodeClick"
              @node-context-menu="onNodeContextMenu"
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
                    @expand-links="onExpandLinks"
                  />
                </TabPanel>

                <!-- Database Tab -->
                <TabPanel value="database">
                  <DatabaseBrowser @add-to-canvas="onAddRecordToCanvas" />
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
        <template v-if="appStore.presentation">
          Visible: {{ vueFlowNodes.length }}/{{ appStore.nodes.length }} | Edges: {{ vueFlowEdges.length }}/{{ appStore.edges.length }}
        </template>
        <template v-else>
          Nodes: {{ vueFlowNodes.length }} | Edges: {{ vueFlowEdges.length }}
        </template>
      </span>
    </div>

    <!-- Node context menu -->
    <ContextMenu ref="nodeContextMenuRef" :model="nodeContextMenuItems" />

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

    <!-- Selective Expand Dialog -->
    <ExpandDialog
      v-model:visible="showExpandDialog"
      :parent-node-label="vueFlowNodes.find(n => n.id === expandDialogNodeId)?.data?.label || expandDialogNodeId"
      :candidates="expandDialogCandidates"
      @expand="onExpandDialogConfirm"
    />

    <!-- Query Dialog -->
    <QueryPanel
      v-model:visible="showQueryDialog"
      @add-to-canvas="onAddRecordToCanvas"
      @add-graph-pattern="onAddGraphPattern"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, markRaw, watch } from "vue";
import { VueFlow, useVueFlow, MarkerType } from '@vue-flow/core'
import { Background } from '@vue-flow/background'
import { MiniMap } from '@vue-flow/minimap'
import { Controls } from '@vue-flow/controls'
import '@vue-flow/core/dist/style.css'
import '@vue-flow/core/dist/theme-default.css'
import '@vue-flow/controls/dist/style.css'
import '@vue-flow/minimap/dist/style.css'

import ContextMenu from 'primevue/contextmenu'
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
import { adapterApi } from './services/adapters'
import NodeTypeManager from "./components/NodeTypeManager.vue";
import FieldManager from "./components/FieldManager.vue";
import DetailPanel from "./components/DetailPanel.vue";
import ExpandDialog from "./components/ExpandDialog.vue";
import QueryPanel from "./components/QueryPanel.vue";

// Import node components
import DefaultNode from './components/nodes/DefaultNode.vue'
import PersonNode from './components/nodes/PersonNode.vue'
import OrganizationNode from './components/nodes/OrganizationNode.vue'
import IconNode from './components/nodes/IconNode.vue'
import ImageNode from './components/nodes/ImageNode.vue'
import GeneralNode from './components/nodes/GeneralNode.vue'
import TitledNode from './components/nodes/TitledNode.vue'

// Node type registry for Vue Flow — unknown types fall back to IconNode
const baseNodeComponentTypes: Record<string, any> = {
  default: markRaw(DefaultNode),
  person: markRaw(PersonNode),
  organization: markRaw(OrganizationNode),
  icon: markRaw(IconNode),
  image: markRaw(ImageNode),
  general: markRaw(GeneralNode),
  titled: markRaw(TitledNode),
}

const nodeComponentTypes = new Proxy(baseNodeComponentTypes, {
  get(target, prop: string) {
    return target[prop] || target['icon']
  }
})

// App store
const appStore = useAppStore()

// Vue Flow instance
const { fitView, screenToFlowCoordinate, setViewport, getViewport } = useVueFlow()

// UI State
const showRightPanel = ref(true)
const showQueryDialog = ref(false)
const activeTab = ref('details')
const linkMode = ref(false)
const search = ref("")
const statusMessage = ref("Ready")
const hasError = ref(false)

// Graph State (local Vue Flow representation)
const vueFlowNodes = ref<any[]>([])
const vueFlowEdges = ref<any[]>([])

// Presentation / Visibility State
const visibleNodeIds = ref<Set<string>>(new Set())
const initialVisibleNodeIds = ref<Set<string>>(new Set()) // immune to collapse
const expandHistory = ref<Map<string, string[]>>(new Map()) // parentId → revealed childIds

// Expand dialog state
const showExpandDialog = ref(false)
const expandDialogNodeId = ref<string>('')
const expandDialogCandidates = ref<{ id: string; label: string; type: string; typeColor: string }[]>([])

// Refs
const graphWrapper = ref<HTMLElement | null>(null)
const nodeContextMenuRef = ref()

// Context menu items (built dynamically on right-click)
const nodeContextMenuItems = ref<any[]>([])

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

// --- Presentation / Visibility ---

function buildAdjacencyList(): Map<string, Set<string>> {
  const adj = new Map<string, Set<string>>()
  for (const node of appStore.nodes) adj.set(node.id, new Set())
  for (const edge of appStore.edges) {
    adj.get(edge.source)?.add(edge.target)
    adj.get(edge.target)?.add(edge.source)
  }
  return adj
}

function computeVisibleFromPresentation(): Set<string> {
  const pres = appStore.presentation
  if (!pres || pres.expansionLevel < 0)
    return new Set(appStore.nodes.map(n => n.id))

  const adj = buildAdjacencyList()
  if (!adj.has(pres.startNode))
    return new Set(appStore.nodes.map(n => n.id))

  const visited = new Set<string>()
  const queue: { id: string; depth: number }[] = [{ id: pres.startNode, depth: 0 }]
  visited.add(pres.startNode)

  while (queue.length > 0) {
    const { id, depth } = queue.shift()!
    if (depth < pres.expansionLevel) {
      for (const neighbor of adj.get(id) || []) {
        if (!visited.has(neighbor)) {
          visited.add(neighbor)
          queue.push({ id: neighbor, depth: depth + 1 })
        }
      }
    }
  }
  return visited
}

function initializeVisibility() {
  expandHistory.value = new Map()
  const visible = computeVisibleFromPresentation()
  visibleNodeIds.value = visible
  initialVisibleNodeIds.value = new Set(visible)
}

function presentationActive(): boolean {
  return !!appStore.presentation
}

function getHiddenNeighbors(nodeId: string): NodeData[] {
  const adj = buildAdjacencyList()
  const neighbors = adj.get(nodeId) || new Set()
  return appStore.nodes.filter(n => neighbors.has(n.id) && !visibleNodeIds.value.has(n.id))
}

function expandNode(nodeId: string, selectedIds?: string[]) {
  const hidden = getHiddenNeighbors(nodeId)
  const toReveal = selectedIds
    ? hidden.filter(n => selectedIds.includes(n.id))
    : hidden

  if (toReveal.length === 0) return

  const parentVfNode = vueFlowNodes.value.find(n => n.id === nodeId)
  const parentPos = parentVfNode?.position || { x: 0, y: 0 }
  const positions = appStore.layout.positions
  const radius = 250

  const revealedIds: string[] = []
  for (let i = 0; i < toReveal.length; i++) {
    const n = toReveal[i]
    visibleNodeIds.value.add(n.id)
    revealedIds.push(n.id)

    // Set position if none stored
    if (!positions[n.id]) {
      const angle = (2 * Math.PI * i) / toReveal.length
      positions[n.id] = {
        x: parentPos.x + radius * Math.cos(angle),
        y: parentPos.y + radius * Math.sin(angle),
      }
    }
  }

  // Record in expand history
  const existing = expandHistory.value.get(nodeId) || []
  expandHistory.value.set(nodeId, [...existing, ...revealedIds])

  loadNodesFromStore()
  loadEdgesFromStore()
}

function collapseNode(nodeId: string) {
  const children = expandHistory.value.get(nodeId)
  if (!children || children.length === 0) return

  // Collect all nodes to hide recursively
  const toHide = new Set<string>()
  const stack = [...children]
  while (stack.length > 0) {
    const cId = stack.pop()!
    if (initialVisibleNodeIds.value.has(cId)) continue // don't hide initial nodes
    if (toHide.has(cId)) continue
    toHide.add(cId)
    // Also collapse children of this node
    const subChildren = expandHistory.value.get(cId)
    if (subChildren) {
      stack.push(...subChildren)
      expandHistory.value.delete(cId)
    }
  }

  // Remove from visibleNodeIds
  for (const id of toHide) {
    visibleNodeIds.value.delete(id)
  }
  expandHistory.value.delete(nodeId)

  loadNodesFromStore()
  loadEdgesFromStore()
}

function onGraphExpand(nodeId: string) {
  const hidden = getHiddenNeighbors(nodeId)
  if (hidden.length === 0) return

  if (hidden.length === 1) {
    expandNode(nodeId)
  } else {
    // Open selective expand dialog
    expandDialogNodeId.value = nodeId
    const parentVfNode = vueFlowNodes.value.find(n => n.id === nodeId)
    expandDialogCandidates.value = hidden.map(n => ({
      id: n.id,
      label: getNodeLabel(n),
      type: appStore.nodeTypesMap[n.type || 'default']?.name || n.type || 'default',
      typeColor: appStore.getTypeColor(n.type || 'default'),
    }))
    showExpandDialog.value = true
  }
}

function onExpandDialogConfirm(selectedIds: string[]) {
  expandNode(expandDialogNodeId.value, selectedIds)
}

// Presentation toolbar controls
const presentationLevel = ref(0)

watch(() => appStore.presentation, (pres) => {
  presentationLevel.value = pres?.expansionLevel ?? 0
}, { immediate: true })

function onPresentationLevelChange(newLevel: number) {
  if (newLevel < 0) newLevel = 0
  appStore.setExpansionLevel(newLevel)
  presentationLevel.value = newLevel
  initializeVisibility()
  loadNodesFromStore()
  loadEdgesFromStore()
}

function onPresentationReset() {
  initializeVisibility()
  loadNodesFromStore()
  loadEdgesFromStore()
}

function onPresentationShowAll() {
  appStore.clearPresentation()
  visibleNodeIds.value = new Set(appStore.nodes.map(n => n.id))
  initialVisibleNodeIds.value = new Set(visibleNodeIds.value)
  expandHistory.value = new Map()
  loadNodesFromStore()
  loadEdgesFromStore()
}

const presentationStartNodeLabel = computed(() => {
  const pres = appStore.presentation
  if (!pres) return ''
  const node = appStore.nodes.find(n => n.id === pres.startNode)
  return node ? getNodeLabel(node) : pres.startNode
})

/**
 * Convert store nodes to Vue Flow format
 */
function loadNodesFromStore() {
  const storeNodes = appStore.nodes
  const positions = appStore.layout.positions
  const isPresenting = presentationActive()
  const adj = isPresenting ? buildAdjacencyList() : null

  const nodesToShow = isPresenting
    ? storeNodes.filter(n => visibleNodeIds.value.has(n.id))
    : storeNodes

  vueFlowNodes.value = nodesToShow.map((node: NodeData) => {
    const position = positions[node.id] || { x: 0, y: 0 }
    const typeDef = appStore.nodeTypesMap[node.type || 'default']
    let hiddenCount = 0
    if (isPresenting && adj) {
      for (const nId of adj.get(node.id) || []) {
        if (!visibleNodeIds.value.has(nId)) hiddenCount++
      }
    }
    return {
      id: node.id,
      type: node.type || 'default',
      position,
      data: {
        ...node.data,
        label: getNodeLabel(node),
        color: appStore.getTypeColor(node.type || 'default'),
        icon: (node.data.icon as string) || typeDef?.icon || 'circle',
        ...(node.source ? { source: node.source } : {}),
        _hiddenNeighborCount: hiddenCount,
      }
    }
  })
}

/**
 * Convert store edges to Vue Flow format
 */
function loadEdgesFromStore() {
  const storeEdges = appStore.edges
  const isPresenting = presentationActive()

  const edgesToShow = isPresenting
    ? storeEdges.filter(e => visibleNodeIds.value.has(e.source) && visibleNodeIds.value.has(e.target))
    : storeEdges

  vueFlowEdges.value = edgesToShow.map((edge: EdgeData) => {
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
  // Build map of updates from visible Vue Flow nodes
  const visibleUpdates = new Map<string, NodeData>()
  const positions: Record<string, { x: number; y: number }> = {}

  for (const vfNode of vueFlowNodes.value) {
    const data = { ...vfNode.data }
    const source = data.source
    delete data.source
    delete data._hiddenNeighborCount
    delete data.color
    // Only strip icon if the type doesn't have it as a user data field
    const typeDef = appStore.nodeTypesMap[vfNode.type || 'default']
    const hasIconField = typeDef?.fields?.some((f: any) => f.name === 'icon')
    if (!hasIconField) delete data.icon
    visibleUpdates.set(vfNode.id, {
      id: vfNode.id,
      type: vfNode.type || 'default',
      data,
      ...(source ? { source } : {})
    })
    positions[vfNode.id] = { x: vfNode.position.x, y: vfNode.position.y }
  }

  if (presentationActive()) {
    // Merge: update visible nodes, keep hidden ones unchanged
    const allNodes = appStore.nodes.map(n => visibleUpdates.get(n.id) || n)
    // Add genuinely new nodes (created on canvas while presenting)
    for (const vfNode of vueFlowNodes.value) {
      if (!appStore.nodes.find(n => n.id === vfNode.id)) {
        allNodes.push(visibleUpdates.get(vfNode.id)!)
        visibleNodeIds.value.add(vfNode.id)
      }
    }
    appStore.setNodes(allNodes)
    // Merge positions (keep hidden node positions)
    Object.assign(appStore.currentFile!.layout.positions, positions)
  } else {
    appStore.setNodes(Array.from(visibleUpdates.values()))
    appStore.currentFile!.layout.positions = positions
  }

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
  const visibleEdges: EdgeData[] = vueFlowEdges.value.map(vfEdge => {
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

  if (presentationActive()) {
    // Keep hidden edges, update/add visible ones
    const visibleEdgeIds = new Set(visibleEdges.map(e => e.id))
    const hiddenEdges = appStore.edges.filter(e =>
      !visibleEdgeIds.has(e.id) &&
      (!visibleNodeIds.value.has(e.source) || !visibleNodeIds.value.has(e.target))
    )
    appStore.setEdges([...visibleEdges, ...hiddenEdges])
  } else {
    appStore.setEdges(visibleEdges)
  }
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
  initializeVisibility()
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
  visibleNodeIds.value = new Set()
  initialVisibleNodeIds.value = new Set()
  expandHistory.value = new Map()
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

function onNodeContextMenu(event: any) {
  event.event.preventDefault()

  // Select the node
  selectedNodeId.value = event.node.id
  selectedEdgeId.value = null

  const vfNode = vueFlowNodes.value.find(n => n.id === event.node.id)
  const hasSource = !!vfNode?.data?.source
  const nodeId = event.node.id

  // Build menu items dynamically
  const items: any[] = []

  // Presentation expand/collapse items
  if (presentationActive()) {
    const hiddenNeighbors = getHiddenNeighbors(nodeId)
    if (hiddenNeighbors.length > 0) {
      items.push({
        label: `Expand (${hiddenNeighbors.length} hidden)`,
        icon: 'pi pi-plus-circle',
        command: () => onGraphExpand(nodeId)
      })
    }
    if (expandHistory.value.has(nodeId) && expandHistory.value.get(nodeId)!.length > 0) {
      items.push({
        label: 'Collapse',
        icon: 'pi pi-minus-circle',
        command: () => collapseNode(nodeId)
      })
    }
  }

  // Set as start node (always available)
  items.push({
    label: 'Set as start node',
    icon: 'pi pi-flag',
    command: () => {
      appStore.setStartNode(nodeId, 0)
      initializeVisibility()
      loadNodesFromStore()
      loadEdgesFromStore()
    }
  })

  if (items.length > 0) items.push({ separator: true })

  if (hasSource) {
    items.push({
      label: 'Expand linked records',
      icon: 'pi pi-expand',
      command: () => onExpandLinks()
    })
    items.push({ separator: true })
  }

  items.push({
    label: 'Edit',
    icon: 'pi pi-pencil',
    command: () => onDetailEdit()
  })
  items.push({
    label: 'Delete',
    icon: 'pi pi-trash',
    class: 'text-red-500',
    command: () => deleteSelected()
  })

  nodeContextMenuItems.value = items
  nodeContextMenuRef.value.show(event.event)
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
    visibleNodeIds.value.add(newNode.id)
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
  visibleNodeIds.value.add(newNode.id)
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
        const updatedTypeDef = appStore.nodeTypesMap[nodeType]
        vfNode.data = {
          ...nodeObj.value,
          color: appStore.getTypeColor(nodeType),
          icon: (nodeObj.value.icon as string) || updatedTypeDef?.icon || 'circle',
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

// --- Database-to-Canvas integration ---

/**
 * Find the primary key value from a record using heuristics
 */
function findRecordPK(record: Record<string, unknown>, entity: string): string | null {
  // Check common PK names
  for (const key of ['id', 'ID', '_id', `${entity}_id`]) {
    if (record[key] != null) return String(record[key])
  }
  // Fallback: first value
  const values = Object.values(record)
  return values.length > 0 ? String(values[0]) : null
}

/**
 * Handle adding a database record to the canvas
 */
function onAddRecordToCanvas(payload: {
  record: Record<string, unknown>
  connection: string
  table: string
  primaryKey: string | null
  primaryKeyValue: string | null
}) {
  const { record, connection, table, primaryKey, primaryKeyValue } = payload
  const sourceKey = primaryKeyValue || findRecordPK(record, table) || ''

  // Check if a node with the same source already exists
  const existing = vueFlowNodes.value.find(n =>
    n.data?.source?.connection === connection &&
    n.data?.source?.table === table &&
    n.data?.source?.key === sourceKey
  )

  if (existing) {
    // Focus existing node
    selectedNodeId.value = existing.id
    selectedEdgeId.value = null
    activeTab.value = 'details'
    fitView({ nodes: [existing.id], padding: 0.5, duration: 300 })
    setStatus(`Node already on canvas: ${existing.data.label || existing.id}`)
    return
  }

  // Create node at viewport center with jitter
  const graphEl = graphWrapper.value
  const centerX = graphEl ? graphEl.clientWidth / 2 : 400
  const centerY = graphEl ? graphEl.clientHeight / 2 : 300
  const position = screenToFlowCoordinate({ x: centerX, y: centerY })
  position.x += (Math.random() - 0.5) * 100
  position.y += (Math.random() - 0.5) * 100

  // Build label from record
  const labelValue = record.name || record.title || record.label || record[primaryKey || 'id'] || table
  const nodeData: Record<string, unknown> = {
    ...record,
    label: String(labelValue),
    source: { connection, table, key: sourceKey }
  }

  const newNode = createNewNode('default', position, nodeData)
  visibleNodeIds.value.add(newNode.id)
  vueFlowNodes.value.push(newNode)
  saveNodesToStore()

  // Select new node and switch to details
  selectedNodeId.value = newNode.id
  selectedEdgeId.value = null
  activeTab.value = 'details'
  setStatus(`Added ${table} record to canvas`)
}

/**
 * Handle adding a graph pattern (vertices + edges) from a query result row
 */
function onAddGraphPattern(payload: {
  connection: string
  vertices: Array<{
    record: Record<string, unknown>
    table: string
    primaryKey: string
    primaryKeyValue: string
  }>
  edges: Array<{
    record: Record<string, unknown>
    label: string
    sourceId: string
    targetId: string
  }>
}) {
  const { connection, vertices, edges } = payload

  // Map vertex source ID (e.g. AGE _id or ArangoDB _id) → canvas node id
  const vertexToNodeId = new Map<string, string>()

  // Viewport center for positioning new nodes
  const graphEl = graphWrapper.value
  const centerX = graphEl ? graphEl.clientWidth / 2 : 400
  const centerY = graphEl ? graphEl.clientHeight / 2 : 300
  const center = screenToFlowCoordinate({ x: centerX, y: centerY })

  const newNodes: any[] = []
  const radius = 200

  for (let i = 0; i < vertices.length; i++) {
    const v = vertices[i]
    const sourceKey = v.primaryKeyValue

    // Already processed in this batch?
    if (vertexToNodeId.has(sourceKey)) continue

    // Already on canvas?
    const existing = vueFlowNodes.value.find(n =>
      n.data?.source?.connection === connection &&
      n.data?.source?.table === v.table &&
      n.data?.source?.key === sourceKey
    )
    if (existing) {
      vertexToNodeId.set(sourceKey, existing.id)
      continue
    }

    // Position radially around center
    const angle = (2 * Math.PI * i) / vertices.length
    const position = {
      x: center.x + radius * Math.cos(angle) + (Math.random() - 0.5) * 50,
      y: center.y + radius * Math.sin(angle) + (Math.random() - 0.5) * 50,
    }

    const labelValue = v.record.name || v.record.title || v.record.label || v.record._key || v.record._id || v.table
    const nodeData: Record<string, unknown> = {
      ...v.record,
      label: String(labelValue),
      source: { connection, table: v.table, key: sourceKey }
    }

    const newNode = createNewNode('default', position, nodeData)
    newNodes.push(newNode)
    vertexToNodeId.set(sourceKey, newNode.id)
  }

  if (newNodes.length > 0) {
    for (const nn of newNodes) visibleNodeIds.value.add(nn.id)
    vueFlowNodes.value.push(...newNodes)
    saveNodesToStore()
  }

  // Add edges between vertices
  const newEdges: any[] = []
  for (const e of edges) {
    const sourceNodeId = vertexToNodeId.get(e.sourceId)
    const targetNodeId = vertexToNodeId.get(e.targetId)
    if (!sourceNodeId || !targetNodeId) continue

    // Check if edge already exists between these nodes
    const edgeExists = vueFlowEdges.value.some(existing =>
      (existing.source === sourceNodeId && existing.target === targetNodeId) ||
      (existing.source === targetNodeId && existing.target === sourceNodeId)
    )
    if (!edgeExists) {
      const newEdge = createNewEdge(sourceNodeId, targetNodeId)
      newEdge.label = e.label
      newEdge.data = { ...e.record }
      newEdges.push(newEdge)
    }
  }

  if (newEdges.length > 0) {
    vueFlowEdges.value.push(...newEdges)
    saveEdgesToStore()
  }

  setStatus(`Added ${newNodes.length} nodes, ${newEdges.length} edges from query`)
}

/**
 * Expand linked records for a database-sourced node
 */
async function onExpandLinks() {
  if (!selectedNode.value?.data?.source) return

  const { connection, table, key } = selectedNode.value.data.source
  const parentId = selectedNode.value.id
  const parentPos = selectedNode.value.position

  setStatus(`Expanding linked records...`)

  try {
    const linkedData = await adapterApi.getLinkedData(connection, table, key)

    if (!linkedData.links || linkedData.links.length === 0) {
      setStatus('No linked records found')
      return
    }

    // Count total records for radial positioning
    let totalRecords = 0
    for (const link of linkedData.links) {
      totalRecords += link.records.length
    }

    const newNodes: any[] = []
    const newEdges: any[] = []
    let recordIndex = 0
    const radius = 250

    for (const link of linkedData.links) {
      for (const record of link.records) {
        const pkValue = findRecordPK(record, link.entity)
        const sourceKey = pkValue || ''

        // Check duplicate
        const existing = vueFlowNodes.value.find(n =>
          n.data?.source?.connection === connection &&
          n.data?.source?.table === link.entity &&
          n.data?.source?.key === sourceKey
        )
        // Also check newly created nodes in this batch
        const existingNew = newNodes.find(n =>
          n.data?.source?.connection === connection &&
          n.data?.source?.table === link.entity &&
          n.data?.source?.key === sourceKey
        )

        if (existing || existingNew) {
          // Create edge to existing node if not already connected
          const targetId = existing?.id || existingNew?.id
          const edgeExists = vueFlowEdges.value.some(e =>
            (e.source === parentId && e.target === targetId) ||
            (e.source === targetId && e.target === parentId)
          ) || newEdges.some(e =>
            (e.source === parentId && e.target === targetId) ||
            (e.source === targetId && e.target === parentId)
          )
          if (!edgeExists && targetId) {
            const edge = link.direction === 'outbound'
              ? createNewEdge(parentId, targetId)
              : createNewEdge(targetId, parentId)
            edge.label = link.relationship
            newEdges.push(edge)
          }
          recordIndex++
          continue
        }

        // Position radially around parent
        const angle = (2 * Math.PI * recordIndex) / totalRecords
        const position = {
          x: parentPos.x + radius * Math.cos(angle),
          y: parentPos.y + radius * Math.sin(angle),
        }

        const labelValue = record.name || record.title || record.label || record[Object.keys(record)[0]] || link.entity
        const nodeData: Record<string, unknown> = {
          ...record,
          label: String(labelValue),
          source: { connection, table: link.entity, key: sourceKey }
        }

        const newNode = createNewNode('default', position, nodeData)
        newNodes.push(newNode)

        // Create edge
        const edge = link.direction === 'outbound'
          ? createNewEdge(parentId, newNode.id)
          : createNewEdge(newNode.id, parentId)
        edge.label = link.relationship
        newEdges.push(edge)

        recordIndex++
      }
    }

    // Add all new nodes and edges
    if (newNodes.length > 0) {
      for (const nn of newNodes) visibleNodeIds.value.add(nn.id)
      vueFlowNodes.value.push(...newNodes)
      saveNodesToStore()
    }
    if (newEdges.length > 0) {
      vueFlowEdges.value.push(...newEdges)
      saveEdgesToStore()
    }

    setStatus(`Expanded: ${newNodes.length} new nodes, ${newEdges.length} new edges`)
  } catch (error) {
    console.error('Failed to expand links:', error)
    setStatus('Failed to expand linked records', true)
  }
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

    // Clean up visibility tracking
    visibleNodeIds.value.delete(nodeId)
    initialVisibleNodeIds.value.delete(nodeId)
    expandHistory.value.delete(nodeId)
    for (const [, children] of expandHistory.value) {
      const idx = children.indexOf(nodeId)
      if (idx !== -1) children.splice(idx, 1)
    }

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
