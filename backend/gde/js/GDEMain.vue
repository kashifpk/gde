<style>
.graph {
  border: 1px solid #837f7f;
  height: 87vh;

}

#graph-div {
  width: 98%;
  margin-top: 9vh;

}

.v-ng-container {
  background-color: #1b1b1b;
}

.add-edge-div {
  border: 1px solid #1d1f22;
  padding: 10px;
}

.status {
  /* border-top: 2px solid #1b1b1b; */
  color:azure
}

.face-circle,
.face-picture {
  transition: all 0.1s linear;
}

/* suppress image events so that mouse events are received
by the background circle. */
.face-picture {
  pointer-events: none;
}
</style>

<template>
  <v-layout>
    <v-app-bar>
      <template v-slot:prepend>

        <v-app-bar-nav-icon :icon="mdiGraph"></v-app-bar-nav-icon>

        <v-btn class="ms-2" title="New graph" :icon="mdiFilePlus" @click="newGraph()"></v-btn>
        <v-btn class="ms-2" title="Load graph" :icon="mdiBookOpenBlankVariantOutline" @click="loadGraph()"></v-btn>
        <v-btn class="ms-2" title="Save graph" :icon="mdiContentSave" @click="saveGraph()"></v-btn>

        <v-spacer />
        <v-text-field label="Graph" v-model="graphName" style="min-width: 12vw;" class="mt-6" variant="outlined" density="compact" ></v-text-field>
        <v-spacer />
        <v-btn class="ms-2" :icon="mdiOpenInNew" title="Open node/edge detail view window"
          @click="openDetailWindow()"></v-btn>
        <v-btn class="ms-2" title="Save SVG" :icon="mdiDownloadCircleOutline" @click="saveSVG"></v-btn>
        <v-text-field v-model="search" label="Search" style="min-width: 12vw;" class="mt-6" @keydown.enter.prevent="doSearch()" variant="outlined" density="compact" ></v-text-field>
        <v-btn class="ms-2" title="Search" :icon="mdiMagnify" @click="doSearch()"></v-btn>
      </template>

      <template v-slot:append>
        <v-switch class="pt-6 pe-4 ms-2" v-model="linkMode" label="Link mode" title="Toggle link mode (L)" color="orange"
          density="compact" inset flat />

      </template>
    </v-app-bar>
  </v-layout>

  <ConfigurationPanel />

  <div id="graph-div" ref="graphDiv">
    <v-network-graph ref="graph" class="graph" :nodes="nodes" :edges="edges" :layouts="layouts" :configs="config"
      :event-handlers="eventHandlers">

      <defs>
        <!-- Cannot use <style> directly due to restrictions of Vue. -->
        <component is="style">
          @font-face { font-family: 'Material Icons'; font-style: normal; font-weight:
          400; src:
          url(http://127.0.0.1:7777/static/fonts/materialicons.woff2)
          format('woff2'); }
        </component>

        <!--
          Define the path for clipping the face image.
          To change the size of the applied node as it changes,
          add the `clipPathUnits="objectBoundingBox"` attribute
          and specify the relative size (0.0~1.0).
        -->
        <clipPath id="faceCircle" clipPathUnits="objectBoundingBox">
          <circle cx="0.5" cy="0.5" r="0.5" />
        </clipPath>
      </defs>

      <!-- Replace the node component -->
      <template #override-node="{ nodeId, scale, config, ...slotProps }">

        <!-- circle for filling background -->
        <circle :r="config.radius * scale" :fill="getNodeColor(nodes[nodeId])" v-bind="slotProps" />

        <!-- Use v-html to interpret escape sequences for icon characters. -->

        <text v-if="nodes[nodeId]._meta.display_type == 'icon'" font-family="Material Icons" :font-size="22 * scale"
          fill="#dddddd" text-anchor="middle" dominant-baseline="central" style="pointer-events: none"
          v-html="nodes[nodeId]._meta.display_value" />

        <!--
          The base position of the <image /> is top left. The node's
          center should be (0,0), so slide it by specifying x and y.
        -->
        <image v-if="nodes[nodeId]._meta.display_type == 'image'" class="face-picture" :x="-config.radius * scale"
          :y="-config.radius * scale" :width="config.radius * scale * 2" :height="config.radius * scale * 2"
          :xlink:href="nodes[nodeId]._meta.display_value" clip-path="url(#faceCircle)" />

        <!-- circle for drawing stroke -->
        <circle class="face-circle" :r="config.radius * scale" fill="none" stroke="#cccccc" :stroke-width="1 * scale"
          v-bind="slotProps" />

      </template>

      <!-- Replace the edge label component -->
      <template #edge-label="{ edge, ...slotProps }">
        <v-edge-label :text="edge._meta.label" fill="#ff00dc" vertical-align="above" v-bind="slotProps" />
      </template>

    </v-network-graph>

  </div>

  <v-dialog id="nodeEditor" tabindex="-1" v-model="displayEditorModal" retain-focus width="auto" scrollable>
    <NodeEditor :mode="editorMode" :node-type="currentNodeType" v-model="nodeObj" @cancel="displayEditorModal = false"
      @save="nodeEditorUpdated()" />
  </v-dialog>

  <div class="text-center status" :class="{ 'text-error': hasError }" style="height: 3vh;">
    {{ statusMessage }}
  </div>
</template>

<script setup lang="ts">

import axios from "axios";

import { VNetworkGraph, VEdgeLabel } from "v-network-graph"
import * as vNG from "v-network-graph"
import "v-network-graph/lib/style.css"

import { useActiveElement, useMagicKeys, whenever } from '@vueuse/core'
import { logicAnd } from '@vueuse/math'

import { onMounted, computed, ref } from "vue";
import {
  mdiGraph, mdiFilePlus, mdiMagnify, mdiBookOpenBlankVariantOutline,
  mdiContentSave, mdiOpenInNew, mdiDownloadCircleOutline
} from '@mdi/js'

import { useStore } from "./store.ts";
import NodeEditor from "./components/NodeEditor.vue";
import ConfigurationPanel from "./components/ConfigurationPanel.vue";

import { getNodeColor, getEdgeColor } from './graph_nodes_utils.ts'
import { GDENode } from "./node_utils.ts"

const store = useStore()
const search = ref("")
const statusMessage = ref("Status")
const hasError = ref(false)

const displayEditorModal = ref(false)

const graphName = ref("untitled")
const graph = ref<vNG.Instance>()
const graphDiv = ref(null)

const detailWindow = ref(null)

const editorMode = ref("")
const selectedNode = ref<GDENode>()
const currentNodeType = ref("")

const newNodePosition = { x: 10, y: 10 }
const nodeObj = ref<GDENode>()

const linkMode = ref(false)
const newLinkFrom = ref("")
const newLinkTo = ref("")

const activeElement = useActiveElement()

const notUsingInput = computed(() =>
  activeElement.value?.tagName !== 'INPUT'
  && activeElement.value?.tagName !== 'TEXTAREA',
)

const isDetailWindowPresent = () => {
  if (detailWindow.value && detailWindow.value.closed)
    detailWindow.value = null

  return detailWindow.value != null
}
const keys = useMagicKeys()
const lKey = keys['l']
const delKey = keys['Delete']
const shiftKey = keys['Shift']
const shiftDel = keys['Shift+Delete']

whenever(logicAnd(lKey, notUsingInput), () => {
  if (!displayEditorModal.value) {
    linkMode.value = !linkMode.value
  }

})

whenever(delKey, () => {
  // console.log("Del key pressed!")
  if(!shiftKey)
    deleteNodeFromGraph()
})

whenever(shiftDel, async () => {
  // console.log("Shift+Del key pressed!")
  let isSuccessful = await deleteNodeFromDB()
  // console.log("DB del successful?", isSuccessful)

  if (isSuccessful === true)
    deleteNodeFromGraph()
})

const nodes = ref({
  // node1: { name: "Node 1", ...other_node_data },
})

const edges = ref({
  // edge1: { source: "node1", target: "node2" },
})

const layouts = ref({
  nodes: {
    // node3: { x: 0, y: 0}
  }
})

const config = ref({
  view: {
    doubleClickZoomEnabled: false,
    scalingObjects: true,
  },
  node: {
    selectable: true,
    label: {
      directionAutoAdjustment: true,
      text: node => node._meta.label,
      color: "yellow"
    }
  },
  edge: {
    selectable: true,
    normal: {
      color: (node: GDENode) => {
        return getEdgeColor(node)
      }
    },
    marker: {
      target: {
        type: 'arrow'
      }
    }
  }
})

const eventHandlers = {
  "node:click": ({ node }) => {
    selectedNode.value = new GDENode(nodes.value[node])
    if (linkMode.value == false) {
      if (isDetailWindowPresent()) {
        let data = nodes.value[node]
        data._key = node
        detailWindow.value.postMessage(
          JSON.stringify({ event: 'show-node', data: data }),
          import.meta.env.VITE_WEBSITE_BASE_URL
        )
      }
      return;
    }


    if (newLinkFrom.value == "") {
      newLinkFrom.value = node
    } else if (newLinkTo.value == "") {
      newLinkTo.value = node
      //addNewEdge()
      showNodeEditor('new', 'edge', null, null)
    }
  },
  "node:dblclick": ({ node }) => {
    showNodeEditor('update', 'node', null, nodes.value[node])
  },
  "edge:click": ({ edge }) => {
    selectedNode.value = new GDENode(edges.value[edge])
  },
  "edge:dblclick": ({ edge }) => {
    showNodeEditor('update', 'edge', null, edges.value[edge])
  },
  "view:click": () => {
    selectedNode.value = null
    if (linkMode.value == true) {
      newLinkFrom.value = ""
      newLinkTo.value = ""
    }
  },
  "view:dblclick": async (e) => {
    showNodeEditor('new', 'node', e)
  }
}

onMounted(async () => {
  await store.loadNodeTypes()
  await store.loadCollectionsConfig()
  await store.loadDBInfo()
});

const deleteNodeFromDB = async (): Promise<boolean> => {
  hasError.value = false

  if (selectedNode.value) {
    let url = import.meta.env.VITE_API_BASE_URL + '/items/' + selectedNode.value._id
    console.log(url)

    await axios.delete(url).then(response => {
      if (response.status != 204) {
        hasError.value = true
        statusMessage.value = "Error deleting node '" + selectedNode.value._id + "'"
        return false
      }

      if (selectedNode.value._is_edge)
        delete edges.value[selectedNode.value._id]
      else
        delete nodes.value[selectedNode.value._id]

      statusMessage.value = "Node '" + selectedNode.value._id + "' deleted"

      return true
    }).catch(error => {
      hasError.value = true
      statusMessage.value = '[' + error.response.status + ' - ' + error.response.statusText + '] ' +
        error.response.data.detail

      return false
    })
  }

  return false
}

const deleteNodeFromGraph = () => {
  if (selectedNode.value) {
    if (selectedNode.value._is_edge)
      delete edges.value[selectedNode.value._id]
    else
      delete nodes.value[selectedNode.value._id]
  }
}

const showNodeEditor = (
  mode: 'new' | 'update',
  nodeType: 'node' | 'edge',
  e = null,
  data: GDENode | null = null
) => {
  console.log(mode, nodeType, e, data)
  editorMode.value = mode
  currentNodeType.value = nodeType

  if (mode == 'new') {
    if (nodeType == 'node') {
      nodeObj.value = new GDENode({_id: ""})
      const point = { x: e.event.offsetX, y: e.event.offsetY }
      // translate coordinates: DOM -> SVG
      const svgPoint = graph.value.translateFromDomToSvgCoordinates(point)
      // console.log(svgPoint)
      newNodePosition.x = svgPoint.x
      newNodePosition.y = svgPoint.y
      // console.log("new node position", newNodePosition)
    }

    if (nodeType == 'edge') {
      // TODO: This should be replaced with auto key generation when key is not passed to items api.
      const linkKey = 'links/' + newLinkFrom.value.replace('/', ':') + '-' + newLinkTo.value.replace('/', ':')
      nodeObj.value = new GDENode({
        _id: linkKey,
        source: newLinkFrom.value,
        target: newLinkTo.value,
      })
    }
  }

  if (mode == 'update') {
    nodeObj.value = data
  }

  displayEditorModal.value = true

}

const nodeEditorUpdated = () => {
  if (editorMode.value == 'new') {
    if (currentNodeType.value == 'node') {
      addNewNode()
    }
    if (currentNodeType.value == 'edge') {
      addNewEdge()
    }
  }

  if (editorMode.value == 'update') {
    updateNode()
  }
}

const addNewNode = () => {
  displayEditorModal.value = false

  console.log("New node's data", nodeObj.value)
  nodes.value[nodeObj.value._id] = nodeObj.value

  layouts.value.nodes[nodeObj.value._id] = { x: newNodePosition.x, y: newNodePosition.y }
  statusMessage.value = "New node '" + nodeObj.value._id + "' added"
}

const addNewEdge = () => {
  displayEditorModal.value = false
  edges.value[nodeObj.value._id] = nodeObj.value

  newLinkFrom.value = ""
  newLinkTo.value = ""
}

const updateNode = () => {
  if (currentNodeType.value == 'node') {
    nodes.value[nodeObj.value._id] = nodeObj.value
  } else {
    edges.value[nodeObj.value._id] = nodeObj.value
  }

  displayEditorModal.value = false
}

const newGraph = () => {
  graphName.value = 'New Graph'
  nodes.value = {}
  edges.value = {}
  layouts.value = { nodes: {} }

  statusMessage.value = 'New graph'

}

const saveGraph = () => {
  hasError.value = false
  statusMessage.value = 'Sending request'

  let url = import.meta.env.VITE_API_BASE_URL + '/user-graphs';
  console.log(url)

  let postData = {
    graph_name: graphName.value,
    // nodes: nodes.value,
    edges: Object.keys(edges.value),
    layout: layouts.value
  };

  axios.post(url, postData).then(response => {
    console.log(response)
    statusMessage.value = response.data
    statusMessage.value = '[' + response.status + ' - ' + response.statusText + '] ' +
      response.data
  }).catch(error => {
    hasError.value = true
    console.log(error)
    statusMessage.value = '[' + error.response.status + ' - ' + error.response.statusText + '] ' +
      error.response.data.detail
  })
}

const loadGraph = () => {
  hasError.value = false
  statusMessage.value = 'Sending request'

  let url = import.meta.env.VITE_API_BASE_URL + '/user-graphs/' + graphName.value;
  console.log(url)



  axios.get(url).then(response => {
    console.log(response)
    // iterate through response.data.nodes object and convert value to GDENode
    console.log(response.data.nodes)
    Object.keys(response.data.nodes).forEach((key: string) => {
      nodes.value[key] = new GDENode(response.data.nodes[key])
    })
    // iterate through response.data.edges array and convert value to GDENode
    Object.keys(response.data.edges).forEach((key: string) => {
      edges.value[key] = new GDENode(response.data.edges[key])
    })

    // nodes.value = response.data.nodes
    // edges.value = response.data.edges
    layouts.value = response.data.layouts
    console.log(nodes.value, edges.value, layouts.value)
    statusMessage.value = '[' + response.status + ' - ' + response.statusText + '] Graph loaded'
  }).catch(error => {
    hasError.value = true
    console.log(error)
    statusMessage.value = '[' + error.response.status + ' - ' + error.response.statusText + '] ' +
      error.response.data.detail
  })
}

const openDetailWindow = () => {
  if (isDetailWindowPresent())
    return

  let url = import.meta.env.VITE_WEBSITE_BASE_URL + '/detail'
  detailWindow.value = window.open(url, "gde_detail")
}

const saveSVG = async () => {
  if (!graph.value) return
  const text = await graph.value.exportAsSvgText({ embedImages: true })
  const url = URL.createObjectURL(new Blob([text], { type: "octet/stream" }))
  const a = document.createElement("a")
  a.href = url
  a.download = "network-graph.svg" // filename to download
  a.click()
  window.URL.revokeObjectURL(url)
}

const doSearch = async () => {
  console.log('Search value: ', search.value)
  let url = import.meta.env.VITE_API_BASE_URL + '/items/' + search.value;

  // get data from url and set it as itemData using async-await syntax
  try {
    const response = await axios.get(url);
    // console.log("Response: ", response)
    const searchedNode = new GDENode(response.data)
    nodes.value[searchedNode._id] = searchedNode
    layouts.value.nodes[searchedNode._id] = { x: 0, y: 0 }
    // console.log(nodes.value)
    // console.log(searchedNode._meta)
    statusMessage.value = search.value + ' node loaded'
    hasError.value = false

  } catch (error) {
    // console.log("Error =>", error)
    statusMessage.value = 'Error fetching node ' + search.value + ' - ' + error.response.statusText
    hasError.value = true
    return
  }
}
</script>
