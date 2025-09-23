<style>
#graph-div {
  width: 100%;
  height: calc(100vh - 64px - 32px); /* Full height minus app bar and status bar */
  position: relative;
}

.graph-container {
  height: 100%;
  width: 100%;
  border: 1px solid rgb(var(--v-border-color));
  position: relative;
  overflow: hidden;
}

.vue-flow__node {
  cursor: pointer;
}

.vue-flow__edge {
  cursor: pointer;
}

.vue-flow__edge-path {
  stroke: rgb(var(--v-theme-on-surface));
  stroke-width: 2;
}

.vue-flow__edge.selected .vue-flow__edge-path {
  stroke: rgb(var(--v-theme-primary));
  stroke-width: 3;
}

.vue-flow__edge-label {
  fill: rgb(var(--v-theme-secondary));
  font-size: 12px;
}

.status {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  height: 32px;
  background-color: rgb(var(--v-theme-surface));
  color: rgb(var(--v-theme-on-surface));
  border-top: 1px solid rgb(var(--v-border-color));
  z-index: 1000;
  display: flex;
  align-items: center;
  padding: 0 16px;
}

/* Vue Flow controls theming */
.vue-flow__controls {
  background: rgb(var(--v-theme-surface)) !important;
  border: 1px solid rgb(var(--v-border-color)) !important;
  border-radius: 4px !important;
}

.vue-flow__controls button {
  background: rgb(var(--v-theme-surface)) !important;
  color: rgb(var(--v-theme-on-surface)) !important;
  border: 1px solid rgb(var(--v-border-color)) !important;
}

.vue-flow__controls button:hover {
  background: rgb(var(--v-theme-surface-variant)) !important;
  color: rgb(var(--v-theme-on-surface)) !important;
}

.vue-flow__controls button:disabled {
  background: rgb(var(--v-theme-surface)) !important;
  color: rgb(var(--v-theme-on-surface-variant)) !important;
  opacity: 0.6 !important;
}

/* Override Vue Flow's default button text color */
.vue-flow__controls-button {
  color: rgb(var(--v-theme-on-surface)) !important;
}

.vue-flow__controls .vue-flow__controls-button svg {
  color: rgb(var(--v-theme-on-surface)) !important;
  fill: rgb(var(--v-theme-on-surface)) !important;
}

/* Vue Flow minimap theming */
.vue-flow__minimap {
  background: rgb(var(--v-theme-surface));
  border: 1px solid rgb(var(--v-border-color));
  border-radius: 4px;
}

.vue-flow__minimap-mask {
  fill: rgb(var(--v-theme-primary));
  fill-opacity: 0.2;
  stroke: rgb(var(--v-theme-primary));
  stroke-width: 1;
}

/* Background pattern theming */
.vue-flow__background {
  background-color: rgb(var(--v-theme-background));
}

.vue-flow__background .vue-flow__background-pattern {
  stroke: rgb(var(--v-border-color));
  opacity: 0.5;
}
</style>

<template>
  <v-app>
    <v-app-bar>
      <template v-slot:prepend>
        <v-app-bar-nav-icon :icon="mdiGraph"></v-app-bar-nav-icon>

        <v-btn class="ms-2" title="New graph" :icon="mdiFilePlus" @click="newGraph()"></v-btn>
        <v-btn class="ms-2" title="Load graph" :icon="mdiBookOpenBlankVariantOutline" @click="loadGraph()"></v-btn>
        <v-btn class="ms-2" title="Save graph" :icon="mdiContentSave" @click="saveGraph()"></v-btn>

        <v-spacer />
        <v-text-field label="Graph" v-model="graphName" style="min-width: 12vw;" class="mt-6" variant="outlined" density="compact"></v-text-field>
        <v-spacer />
        <v-btn class="ms-2" :icon="mdiOpenInNew" title="Open node/edge detail view window" @click="openDetailWindow()"></v-btn>
        <v-btn class="ms-2" title="Save SVG" :icon="mdiDownloadCircleOutline" @click="saveSVG"></v-btn>
        <v-text-field v-model="search" label="Search" style="min-width: 12vw;" class="mt-6" @keydown.enter.prevent="doSearch()" variant="outlined" density="compact"></v-text-field>
        <v-btn class="ms-2" title="Search" :icon="mdiMagnify" @click="doSearch()"></v-btn>
      </template>

      <template v-slot:append>
        <ThemeToggle class="me-2" />
        <v-switch class="pt-6 pe-4 ms-2" v-model="linkMode" label="Link mode" title="Toggle link mode (L)" color="orange" density="compact" inset flat />
      </template>
    </v-app-bar>

    <v-main>
      <div id="graph-div" ref="graphDiv" @click="debugClick" @dblclick="debugDoubleClick" @wheel="debugWheel">
    <VueFlow
      v-model:nodes="vueFlowNodes"
      v-model:edges="vueFlowEdges"
      :node-types="nodeTypes"
      class="graph-container"
      :default-viewport="{ zoom: 1 }"
      :min-zoom="0.1"
      :max-zoom="4"
      :zoom-on-double-click="false"
      @node-click="onNodeClick"
      @edge-click="onEdgeClick"
      @node-double-click="onNodeDoubleClick"
      @edge-double-click="onEdgeDoubleClick"
      @pane-click="onPaneClick"
      @pane-double-click="onPaneDoubleClick"
      @connect="onConnect"
      @nodes-change="onNodesChange"
      @edges-change="onEdgesChange"
      @pane-ready="onPaneReadyHandler"
    >
      <!-- Background pattern -->
      <Background :pattern-color="backgroundPatternColor" :gap="20" />
      
      <!-- Minimap -->
      <MiniMap />
      
      <!-- Controls -->
      <Controls />
      
      <!-- Control Panel -->
      <Panel position="top-left">
        <div class="controls-panel">
          <v-btn
            size="small"
            color="primary"
            @click="handleFitView"
            class="mb-2"
          >
            Fit View
          </v-btn>
          <v-btn
            size="small"
            :color="linkMode ? 'orange' : 'default'"
            @click="linkMode = !linkMode"
            class="mb-2"
          >
            {{ linkMode ? 'Exit Link' : 'Link Mode' }}
          </v-btn>
        </div>
      </Panel>
    </VueFlow>
  </div>

  <v-dialog id="nodeEditor" tabindex="-1" v-model="displayEditorModal" retain-focus width="auto" scrollable>
    <NodeEditor
      :mode="editorMode"
      :node-type="currentNodeType"
      v-model="nodeObj"
      @cancel="displayEditorModal = false"
      @save="nodeEditorUpdated()"
    />
  </v-dialog>

      <div class="status" :class="{ 'text-error': hasError }">
        {{ statusMessage }}
      </div>

      <ConfigurationPanel />
    </v-main>
  </v-app>
</template>

<script setup lang="ts">
import axios from "axios";
import { ref, onMounted, computed, nextTick } from "vue";
import { VueFlow, Panel, useVueFlow } from '@vue-flow/core'
import { Background } from '@vue-flow/background'
import { MiniMap } from '@vue-flow/minimap'
import { Controls } from '@vue-flow/controls'
import { useTheme } from 'vuetify'
import '@vue-flow/core/dist/style.css'
import '@vue-flow/core/dist/theme-default.css'
import '@vue-flow/controls/dist/style.css'
import '@vue-flow/minimap/dist/style.css'

import { useActiveElement, useMagicKeys, whenever } from '@vueuse/core'
import { logicAnd } from '@vueuse/math'

import {
  mdiGraph, mdiFilePlus, mdiMagnify, mdiBookOpenBlankVariantOutline,
  mdiContentSave, mdiOpenInNew, mdiDownloadCircleOutline
} from '@mdi/js'

import { useAppStore } from "./stores/app.ts";
import NodeEditor from "./components/NodeEditor.vue";
import ConfigurationPanel from "./components/ConfigurationPanel.vue";
import ThemeToggle from "./components/ThemeToggle.vue";

import { 
  convertNodesToVueFlow, 
  convertEdgesToVueFlow,
  convertVueFlowNodesToVNG,
  convertVueFlowEdgesToVNG,
  createNewVueFlowNode,
  createNewVueFlowEdge
} from './vueflow_utils'
import { GDENode } from "./node_utils.ts"
import { nodeTypes } from './components/nodes'

const store = useAppStore()
const theme = useTheme()
const search = ref("")
const statusMessage = ref("Status")
const hasError = ref(false)

const displayEditorModal = ref(false)

const graphName = ref("untitled")
const graphDiv = ref(null)
const detailWindow = ref(null)

const editorMode = ref("")
const selectedNodeId = ref<string>("")
const selectedEdgeId = ref<string>("")
const currentNodeType = ref("")

const nodeObj = ref<GDENode>()

const linkMode = ref(false)
const newLinkFrom = ref("")
const newLinkTo = ref("")

// Vue Flow instance
const { fitView, screenToFlowCoordinate, onPaneReady } = useVueFlow()

// Debug Vue Flow initialization
onPaneReady(() => {
  console.log('Vue Flow pane ready')
})

// Original v-network-graph data structures for compatibility
const nodes = ref<Record<string, GDENode>>({})
const edges = ref<Record<string, GDENode>>({})
const layouts = ref({ nodes: {} })

// Store position for new nodes
const newNodePosition = ref<{x: number, y: number} | null>(null)

// Store handle information for new edges
const newEdgeHandles = ref<{sourceHandle: string | null, targetHandle: string | null} | null>(null)

// Vue Flow data structures
const vueFlowNodes = ref([])
const vueFlowEdges = ref([])

// Theme-aware computed properties
const backgroundPatternColor = computed(() => {
  return theme.global.name.value === 'light' ? '#e0e0e0' : '#404040'
})

// Keyboard handling
const activeElement = useActiveElement()
const notUsingInput = computed(() =>
  activeElement.value?.tagName !== 'INPUT'
  && activeElement.value?.tagName !== 'TEXTAREA',
)

const keys = useMagicKeys()
const lKey = keys['l']
const delKey = keys['Delete']
const shiftKey = keys['Shift']
const shiftDel = keys['Shift+Delete']
const escKey = keys['Escape']

// Keyboard shortcuts
whenever(logicAnd(lKey, notUsingInput), () => {
  if (!displayEditorModal.value) {
    linkMode.value = !linkMode.value
  }
})

whenever(delKey, () => {
  if (!shiftKey.value) {
    deleteNodeFromGraph()
  }
})

whenever(shiftDel, async () => {
  let isSuccessful = await deleteNodeFromDB()
  if (isSuccessful === true) {
    deleteNodeFromGraph()
  }
})

whenever(escKey, () => {
  if (linkMode.value) {
    linkMode.value = false
    newLinkFrom.value = ""
    newLinkTo.value = ""
    statusMessage.value = "Link mode cancelled"
  }
})

onMounted(async () => {
  await store.loadNodeTypes()
  await store.loadCollectionsConfig()
  await store.loadDBInfo()
});

// Vue Flow event handlers
const onNodeClick = (event: any) => {
  const nodeId = event.node.id
  selectedNodeId.value = nodeId
  selectedEdgeId.value = ""
  
  if (linkMode.value === false) {
    if (isDetailWindowPresent()) {
      const data = nodes.value[nodeId]
      if (data) {
        const nodeData = { ...data, _key: nodeId }
        detailWindow.value.postMessage(
          JSON.stringify({ event: 'show-node', data: nodeData }),
          import.meta.env.VITE_WEBSITE_BASE_URL
        )
      }
    }
    return;
  }

  // Link mode handling
  if (newLinkFrom.value === "") {
    newLinkFrom.value = nodeId
    statusMessage.value = `Link from: ${nodeId}. Click target node.`
  } else if (newLinkTo.value === "") {
    newLinkTo.value = nodeId
    showNodeEditor('new', 'edge', null, null)
  }
}

const onEdgeClick = (event: any) => {
  selectedEdgeId.value = event.edge.id
  selectedNodeId.value = ""
}

const onNodeDoubleClick = (event: any) => {
  const nodeId = event.node.id
  const nodeData = nodes.value[nodeId]
  if (nodeData) {
    showNodeEditor('update', 'node', null, nodeData)
  }
}

const onEdgeDoubleClick = (event: any) => {
  const edgeId = event.edge.id
  const edgeData = edges.value[edgeId]
  if (edgeData) {
    showNodeEditor('update', 'edge', null, edgeData)
  }
}

const onPaneClick = (event: any) => {
  console.log('Pane clicked', event)
  selectedNodeId.value = ""
  selectedEdgeId.value = ""
  if (linkMode.value === true) {
    newLinkFrom.value = ""
    newLinkTo.value = ""
    statusMessage.value = "Link cancelled"
  }
}

const onPaneReadyHandler = () => {
  console.log('Pane ready event fired')
  statusMessage.value = 'Vue Flow ready - Testing event handlers...'
}

// Debug functions to test if events reach the container
const debugClick = (event: any) => {
  console.log('DIV click detected', event.target)
  statusMessage.value = 'DIV click detected'
}

const debugDoubleClick = (event: any) => {
  console.log('DIV double-click detected', event.target)
  statusMessage.value = 'Double-click detected - creating node'
  
  // Check if the double-click is on the pane (not on a node or edge)
  if (event.target.classList.contains('vue-flow__pane')) {
    const position = screenToFlowCoordinate({
      x: event.clientX,
      y: event.clientY
    })
    showNodeEditor('new', 'node', position)
  }
}

const debugWheel = (event: any) => {
  console.log('DIV wheel detected', event)
  statusMessage.value = 'DIV wheel detected'
}

const onPaneDoubleClick = (event: any) => {
  console.log('Pane double-clicked', event)
  statusMessage.value = 'Double-click detected - creating node'
  const position = screenToFlowCoordinate({
    x: event.clientX,
    y: event.clientY
  })
  showNodeEditor('new', 'node', position)
}

const onConnect = (connection: any) => {
  console.log('Connection created:', connection)
  console.log('Source handle:', connection.sourceHandle)
  console.log('Target handle:', connection.targetHandle)
  statusMessage.value = 'Connection detected - creating edge'
  
  // Set the connection details for edge creation
  newLinkFrom.value = connection.source
  newLinkTo.value = connection.target
  
  // Store handle information
  newEdgeHandles.value = {
    sourceHandle: connection.sourceHandle,
    targetHandle: connection.targetHandle
  }
  
  // Open the edge editor dialog  
  showNodeEditor('new', 'edge', null, null)
}

const onNodesChange = (changes: any) => {
  // Handle node position updates
  changes.forEach((change: any) => {
    if (change.type === 'position' && change.position) {
      const nodeId = change.id
      if (layouts.value.nodes[nodeId]) {
        layouts.value.nodes[nodeId] = change.position
      }
    }
  })
}

const onEdgesChange = (changes: any) => {
  // Handle edge changes if needed
}

// Utility functions
const isDetailWindowPresent = () => {
  if (detailWindow.value && detailWindow.value.closed)
    detailWindow.value = null
  return detailWindow.value != null
}

const handleFitView = () => {
  if (vueFlowNodes.value.length > 0) {
    fitView({ padding: 0.1, includeHiddenNodes: false, duration: 300 })
  } else {
    statusMessage.value = 'No nodes to fit in view'
  }
}


const syncToVueFlow = () => {
  vueFlowNodes.value = convertNodesToVueFlow(nodes.value, layouts.value.nodes)
  vueFlowEdges.value = convertEdgesToVueFlow(edges.value)
}

const syncFromVueFlow = () => {
  const { nodes: convertedNodes, layouts: convertedLayouts } = convertVueFlowNodesToVNG(vueFlowNodes.value)
  const convertedEdges = convertVueFlowEdgesToVNG(vueFlowEdges.value)
  
  nodes.value = convertedNodes
  edges.value = convertedEdges
  layouts.value.nodes = convertedLayouts
}

// Node/Edge management
const deleteNodeFromDB = async (): Promise<boolean> => {
  hasError.value = false

  const nodeId = selectedNodeId.value || selectedEdgeId.value
  if (!nodeId) return false

  const url = import.meta.env.VITE_API_BASE_URL + '/items/' + nodeId
  
  try {
    const response = await axios.delete(url)
    if (response.status !== 204) {
      hasError.value = true
      statusMessage.value = "Error deleting node '" + nodeId + "'"
      return false
    }

    statusMessage.value = "Node '" + nodeId + "' deleted"
    return true
  } catch (error) {
    hasError.value = true
    statusMessage.value = '[' + error.response.status + ' - ' + error.response.statusText + '] ' +
      error.response.data.detail
    return false
  }
}

const deleteNodeFromGraph = () => {
  const nodeId = selectedNodeId.value
  const edgeId = selectedEdgeId.value

  if (nodeId && nodes.value[nodeId]) {
    delete nodes.value[nodeId]
    delete layouts.value.nodes[nodeId]
    // Remove associated edges
    Object.keys(edges.value).forEach(edgeKey => {
      const edge = edges.value[edgeKey]
      if (edge.source === nodeId || edge.target === nodeId) {
        delete edges.value[edgeKey]
      }
    })
    syncToVueFlow()
  } else if (edgeId && edges.value[edgeId]) {
    delete edges.value[edgeId]
    syncToVueFlow()
  }
}

const showNodeEditor = (
  mode: 'new' | 'update',
  nodeType: 'node' | 'edge',
  position: any = null,
  data: GDENode | null = null
) => {
  editorMode.value = mode
  currentNodeType.value = nodeType
  
  // Store position for new nodes
  if (mode === 'new' && nodeType === 'node' && position) {
    newNodePosition.value = position
  }

  if (mode === 'new') {
    if (nodeType === 'node') {
      nodeObj.value = new GDENode({ _id: "" })
    } else if (nodeType === 'edge') {
      const linkKey = 'links/' + newLinkFrom.value.replace('/', ':') + '-' + newLinkTo.value.replace('/', ':')
      nodeObj.value = new GDENode({
        _id: linkKey,
        source: newLinkFrom.value,
        target: newLinkTo.value,
      })
    }
  } else if (mode === 'update') {
    nodeObj.value = data
  }

  displayEditorModal.value = true
}

const nodeEditorUpdated = () => {
  if (editorMode.value === 'new') {
    if (currentNodeType.value === 'node') {
      addNewNode()
    } else if (currentNodeType.value === 'edge') {
      addNewEdge()
    }
  } else if (editorMode.value === 'update') {
    updateNode()
  }
}

const addNewNode = () => {
  displayEditorModal.value = false
  
  const nodeId = nodeObj.value._id
  nodes.value[nodeId] = nodeObj.value
  
  // Use position from double-click or default
  const position = newNodePosition.value || { x: 10, y: 10 }
  layouts.value.nodes[nodeId] = position
  newNodePosition.value = null // Clear stored position
  
  syncToVueFlow()
  statusMessage.value = "New node '" + nodeId + "' added"
}

const addNewEdge = () => {
  displayEditorModal.value = false
  
  const edgeId = nodeObj.value._id
  const edgeData = nodeObj.value
  
  // Add handle information if available
  if (newEdgeHandles.value) {
    edgeData.sourceHandle = newEdgeHandles.value.sourceHandle
    edgeData.targetHandle = newEdgeHandles.value.targetHandle
  }
  
  edges.value[edgeId] = edgeData
  
  syncToVueFlow()
  
  newLinkFrom.value = ""
  newLinkTo.value = ""
  linkMode.value = false
  newEdgeHandles.value = null // Clear stored handles
  statusMessage.value = "New edge '" + edgeId + "' added"
}

const updateNode = () => {
  const nodeId = nodeObj.value._id
  
  if (currentNodeType.value === 'node') {
    nodes.value[nodeId] = nodeObj.value
  } else {
    edges.value[nodeId] = nodeObj.value
  }
  
  syncToVueFlow()
  displayEditorModal.value = false
  statusMessage.value = "Node '" + nodeId + "' updated"
}

// Graph operations
const newGraph = () => {
  graphName.value = 'New Graph'
  nodes.value = {}
  edges.value = {}
  layouts.value = { nodes: {} }
  syncToVueFlow()
  statusMessage.value = 'New graph'
}

const saveGraph = () => {
  hasError.value = false
  statusMessage.value = 'Sending request'

  const url = import.meta.env.VITE_API_BASE_URL + '/user-graphs'
  const postData = {
    graph_name: graphName.value,
    edges: Object.keys(edges.value),
    layout: layouts.value
  }

  axios.post(url, postData).then(response => {
    statusMessage.value = '[' + response.status + ' - ' + response.statusText + '] ' + response.data
  }).catch(error => {
    hasError.value = true
    statusMessage.value = '[' + error.response.status + ' - ' + error.response.statusText + '] ' +
      error.response.data.detail
  })
}

const loadGraph = () => {
  hasError.value = false
  statusMessage.value = 'Sending request'

  const url = import.meta.env.VITE_API_BASE_URL + '/user-graphs/' + graphName.value

  axios.get(url).then(response => {
    // Convert loaded data to GDENode instances
    Object.keys(response.data.nodes).forEach((key: string) => {
      nodes.value[key] = new GDENode(response.data.nodes[key])
    })
    Object.keys(response.data.edges).forEach((key: string) => {
      edges.value[key] = new GDENode(response.data.edges[key])
    })

    layouts.value = response.data.layouts
    syncToVueFlow()
    
    // Auto-fit view after loading nodes
    nextTick(() => {
      setTimeout(() => {
        fitView()
      }, 100)
    })
    
    statusMessage.value = '[' + response.status + ' - ' + response.statusText + '] Graph loaded'
  }).catch(error => {
    hasError.value = true
    statusMessage.value = '[' + error.response.status + ' - ' + error.response.statusText + '] ' +
      error.response.data.detail
  })
}

const openDetailWindow = () => {
  if (isDetailWindowPresent()) return
  
  const url = import.meta.env.VITE_WEBSITE_BASE_URL + '/detail'
  detailWindow.value = window.open(url, "gde_detail")
}

const saveSVG = async () => {
  // This would need to be implemented with Vue Flow's export functionality
  statusMessage.value = "SVG export not yet implemented for Vue Flow"
}

const doSearch = async () => {
  try {
    const url = import.meta.env.VITE_API_BASE_URL + '/items/' + search.value
    const response = await axios.get(url)
    
    const searchedNode = new GDENode(response.data)
    nodes.value[searchedNode._id] = searchedNode
    layouts.value.nodes[searchedNode._id] = { x: 0, y: 0 }
    
    syncToVueFlow()
    statusMessage.value = search.value + ' node loaded'
    hasError.value = false
  } catch (error) {
    statusMessage.value = 'Error fetching node ' + search.value + ' - ' + error.response.statusText
    hasError.value = true
  }
}
</script>