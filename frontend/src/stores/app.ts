import axios from 'axios'
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getNodeTypes, getCollectionsConfig } from '../graph_nodes_utils'
import type { NodeTypesMap, CollectionsConfigMap } from '../type_defs'

export const useAppStore = defineStore('gde', () => {
  const nodeTypes = ref<NodeTypesMap>()
  const collectionsConfig = ref<CollectionsConfigMap>()
  const vertices = ref<string[]>([])
  const edges = ref<string[]>([])

  async function loadNodeTypes() {
    nodeTypes.value = await getNodeTypes()
  }

  async function loadCollectionsConfig() {
    collectionsConfig.value = await getCollectionsConfig()
  }

  async function loadDBInfo() {
    try {
      const url = import.meta.env.VITE_API_BASE_URL + '/info/vertices';
      const response = await axios.get(url);
      vertices.value = response.data

    } catch (error) {
      console.log("Error fetching vertices list =>", error)
    }

    try {
      const url = import.meta.env.VITE_API_BASE_URL + '/info/edges';
      const response = await axios.get(url);
      edges.value = response.data

    } catch (error) {
      console.log("Error fetching edges list =>", error)
    }
  }

  return { nodeTypes, loadNodeTypes, collectionsConfig, loadCollectionsConfig, vertices, edges, loadDBInfo }
})
