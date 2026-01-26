<style scoped>

  .node-container {
    border-left: solid 3px #fff;
    padding-left: 1em;
  }

  .node-info {
    /* padding: 1em; */
    display: flex;
    gap: 2em;
    padding-bottom: 2em;

  }

  .info-table {
    width: 100%;
  }

  .info-table th {
    width: 15%;
    text-align: left;
    padding: 0.5rem;
    background-color: var(--p-surface-100);
  }

  .info-table td {
    padding: 0.5rem;
  }

  .info-table tr:nth-child(even) {
    background-color: var(--p-surface-50);
  }

  .linked-content {
    display: flex;
    gap: 1em;
    margin-left: 1em;
    flex-wrap: wrap;
  }
</style>

<template>
  <div class="node-container" :style="{ borderColor: getRandomColor() }">
    <h5 v-if="title"> {{ title }}</h5>
    <h4>{{ nodeInfo._meta?.label }}</h4>
    <div class="node-info">

      <img
        v-if="nodeInfo._meta?.display_type=='image'"
        :src="nodeInfo._meta?.display_value" style="max-width: 100%;"
      />

      <DataTable :value="tableData" class="info-table" stripedRows size="small">
        <Column field="key" header="Property" style="width: 20%"></Column>
        <Column field="value" header="Value"></Column>
      </DataTable>

      <Divider v-if="nodeInfo.hasOwnProperty('extra_info') && Object.keys(nodeInfo.extra_info).length > 0" />

      <DataTable
        v-if="nodeInfo.hasOwnProperty('extra_info') && Object.keys(nodeInfo.extra_info).length > 0"
        :value="extraInfoData"
        class="info-table"
        stripedRows
        size="small"
      >
        <Column field="key" header="Extra Info" style="width: 20%"></Column>
        <Column field="value" header="Value"></Column>
      </DataTable>
    </div>

    <div v-if="showLinks==true && nodeInfo._links?.length > 0" class="linked-content">
      <div v-for="linkData in nodeInfo._links" :key="linkData._key">
        <NodeInfoDisplay :title="linkTitle(linkData)" :node-info="linkData.linked_node" />
      </div>
    </div>
  </div>

</template>

<script setup lang="ts">
  import { onMounted, ref, computed } from "vue"
  import type {LinkInfo, NodeInformationSchema} from "../type_defs.ts"

  interface Props {
    title: String | unknown
    showLinks?: boolean
    nodeInfo: NodeInformationSchema
  }
  const props = defineProps<Props>()

  const firstLevelKeys = ref([])
  const hiddenFields = ref(['extra_info', '_meta', '_key', '_links'])

  // Convert object to array format for DataTable
  const tableData = computed(() => {
    return firstLevelKeys.value.map(key => ({
      key: key,
      value: props.nodeInfo[key]
    }))
  })

  const extraInfoData = computed(() => {
    if (!props.nodeInfo.extra_info) return []
    return Object.keys(props.nodeInfo.extra_info).map(key => ({
      key: key,
      value: props.nodeInfo.extra_info[key]
    }))
  })

  onMounted(async () => {
    // get all property names from itemData.value into firstLevelKeys array
    firstLevelKeys.value = Object.keys(props.nodeInfo)

    // remove hiddenFields values from firstLevelKeys
    firstLevelKeys.value = firstLevelKeys.value.filter(k => !hiddenFields.value.includes(k))

  })

  const getRandomColor = () => {
    return "hsl(" + Math.random() * 360 + ", 100%, 75%)";
  }

  const linkTitle = (link: LinkInfo) => {
    console.log('----------------')
    console.log(props.nodeInfo)
    console.log(link)
    if (link.source == props.nodeInfo._key)
      return props.nodeInfo._meta?.label + " -> " + link._meta?.label + " -> " + link.linked_node._meta?.label
    else
      return link.linked_node._meta?.label +  " -> " + link._meta?.label + " -> " + props.nodeInfo._meta?.label
  }
</script>
