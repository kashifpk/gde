import axios from "axios"
import type { NodeType, NodeTypesMap, CollectionConfig, CollectionsConfigMap } from "./type_defs.ts"
import { GDENode } from "./node_utils.ts"

export function getEdgeColor(node: GDENode) {
  if (node._meta.hasOwnProperty('display_type') && node._meta.display_type == 'color')
    return node._meta.display_value
  else
    return 'white'
}

export function getNodeColor(node: GDENode) {
  if (node._meta.display_type) {
    if (node._meta.display_type == 'color')
      return node._meta.display_value
    else
      return '#1b1b1b'
  } else {
    return 'white'
  }
}

export async function getNodeTypes(): Promise<NodeTypesMap> {
  const url = import.meta.env.VITE_API_BASE_URL + '/node-types';
  console.log('DEBUG: getNodeTypes URL:', url);
  console.log('DEBUG: VITE_API_BASE_URL:', import.meta.env.VITE_API_BASE_URL);
  const response = await axios.get(url);

  console.log("getNodeTypes response:", response)
  if (response.status !== 200) {
    console.log("error:", response.statusText, response)
  }

  // convert response.data list to an object with attribute name fetched from lists element _key
  const nodeTypes = response.data.map((x: NodeType) => ({ [x._key]: x }))
    .reduce((acc, curr) => {
      Object.assign(acc, curr);
      return acc;
    }, {});

  return nodeTypes

}

export async function getCollectionsConfig(): Promise<CollectionsConfigMap> {
  try {
    const url = import.meta.env.VITE_API_BASE_URL + '/collections-config';
    const response = await axios.get(url);
    if (response.status !== 200) {
      console.log("error fetching collections config:", response.statusText, response)
    }

    // convert response.data list to an object with attribute name fetched from lists element _key
    const collectionsConfigData = response.data.map((x: CollectionConfig) => ({ [x._key]: x }))
      .reduce((acc: string, curr: any) => {
        Object.assign(acc, curr);
        return acc;
      }, {});

    return collectionsConfigData

  } catch (error) {
    console.log("Error fetching collections config =>", error)
  }

}