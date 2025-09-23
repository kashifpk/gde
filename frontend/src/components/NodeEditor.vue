<template>
  <v-card
    density="comfortable"
    min-width="40vw"
    max-width="80vw"
    prepend-icon="mdi-update"
    :title="props.nodeType === 'edge' ? 'Add/Update Edge' : 'Add/Update Node'"
    elevated
  >
    <!-- Edge Type Selector in top-right -->
    <template v-slot:append v-if="props.nodeType === 'edge'">
      <div class="d-flex align-center mr-4">
        <span class="text-caption mr-2">Edge Type:</span>
        <v-btn-toggle
          v-model="selectedEdgeType"
          mandatory
          density="compact"
          variant="outlined"
          divided
        >
          <v-btn value="default" size="small">Bezier</v-btn>
          <v-btn value="smoothstep" size="small">Smooth</v-btn>
          <v-btn value="straight" size="small">Straight</v-btn>
        </v-btn-toggle>
      </div>
    </template>
    <v-card-text v-if="props.modelValue">
      <p class="text-error" v-if="errorMessage">{{ errorMessage }}</p>
      <DataEditor :fields="editorFields" v-model="fieldsData" initial-mode="edit" />
      <hr />
      <form v-if="isExtraInfoAllowed()">
        <label for="extra-info">Extra info</label>
        <Codemirror id="extra-info"
          v-model="extra_info"
          :style="{height: '240px'}"
          :extensions="codemirrorExtensions"
        />
      </form>
    </v-card-text>


    <template v-slot:actions>
      <v-spacer></v-spacer>
      <v-btn size="large" :prepend-icon="mdiCloseCircle" @click="$emit('cancel')">
        <template v-slot:prepend>
          <v-icon color="danger"></v-icon>
        </template>
        Cancel
      </v-btn>
      <v-btn size="large" :prepend-icon="mdiCheckCircle" @click="save()">
        <template v-slot:prepend>
          <v-icon color="success"></v-icon>
        </template>
        Save
      </v-btn>
    </template>
  </v-card>

</template>

<script setup lang="ts">

  import axios from "axios"
  import { onMounted, ref, watch } from "vue"
  import { mdiCheckCircle, mdiCloseCircle } from '@mdi/js'

  import { Codemirror } from "vue-codemirror"
  import { json } from "@codemirror/lang-json"
  import { python } from "@codemirror/lang-python"
  import { oneDark } from "@codemirror/theme-one-dark"
  import { EditorView } from "@codemirror/view"

  import type { FieldSpecification } from "../type_defs.ts"
  import { useAppStore } from '../stores/app.ts'
  import { GDENode } from "../node_utils"
  import DataEditor from "./DataEditor.vue"

  interface ExpectedModelValue {
    _key?: string
    _id?: string
    _collection?: string
    node_type?: string
    [x: string]: unknown  // allow extra fields

  }

  interface Props {
    modelValue: GDENode
    // modelValue: ExpectedModelValue
    mode: string
    nodeType: string
  }

  const props = defineProps<Props>()

  const emit = defineEmits(['update:modelValue', 'cancel', 'save'])

  const codemirrorExtensions = [
    json(),
    EditorView.theme({
      '&': { fontSize: '14px' },
      '.cm-focused': { outline: 'none' }
    })
  ]

  // const nodeKeyTextBox = ref()
  const store = useAppStore()
  const errorMessage = ref("")
  const extra_info = ref("")
  const fieldsData = ref<ExpectedModelValue>({})
  const nodeTypes = ref({})
  const collectionsConfig = ref({})
  const nodeTypeNames = ref([])
  const editorFields = ref<FieldSpecification[]>([])
  const selectedEdgeType = ref('default')


  onMounted(async () => {
    fieldsData.value = {...props.modelValue.node_obj}

    // add _id field to fieldsData.value if not already present
    if (fieldsData.value._id == undefined)
      fieldsData.value._id = ""

    let is_edge = props.nodeType == "edge"
    
    // Initialize edge type for edges
    if (is_edge) {
      selectedEdgeType.value = props.modelValue.type || 'default'
    }

    // only use collectionsConfig where is_edge matches node type
    for(let collection in store.collectionsConfig) {
      if(store.collectionsConfig[collection].is_edge == is_edge) {
        collectionsConfig.value[collection] = store.collectionsConfig[collection]
      }
    }

    // set nodeTypes.value to only those nodes in store.nodeTypes where is_edge matches the node type
    for(let nodeType in store.nodeTypes) {
      if(store.nodeTypes[nodeType].is_edge == is_edge) {
        nodeTypes.value[nodeType] = store.nodeTypes[nodeType]
      }
    }

    nodeTypeNames.value = Object.keys(nodeTypes.value)
    updateFieldsData()
    buildEditorFields()

    // TODO: Determine extra info from collection config or node type information
    // create new object with all fields from props.modelValue.node_obj unless the key starts with underscore
    let extraFields = Object.fromEntries(
      Object.entries(props.modelValue.node_obj)
      .filter(([key]) => !key.startsWith('_'))
      .filter(([key]) => !editorFields.value.find(field => field.name == key))
    )

    if (is_edge) {
      delete extraFields.source
      delete extraFields.target
      delete extraFields.type
      delete extraFields.sourceHandle
      delete extraFields.targetHandle
    }

    extra_info.value = JSON.stringify(extraFields, null, 2)

  })

  watch(
    fieldsData,
    () => {
      buildEditorFields()
    },
    { deep: true }
  )

  // specify return type of arrow function as boolean

  const isExtraInfoAllowed = (): boolean => {
    // TODO: Actually determine this from either collection config or node type information
    if (fieldsData.value._collection) {
      if (collectionsConfig.value[fieldsData.value._collection]) {
        return collectionsConfig.value[fieldsData.value._collection].allow_extra_fields
      }
    }
    return false
  }
  const updateFieldsData = () => {
    // set the label and node type fields for DataEditor
    const nodeObj = new GDENode(props.modelValue)

    fieldsData.value._collection = nodeObj._collection
    fieldsData.value._key = nodeObj._key
    // fieldsData.value.label = fieldsData.value._meta.label == undefined ? "" : fieldsData.value._meta.label
    // fieldsData.value.node_type = fieldsData.value._meta.node_type == undefined ? "" : fieldsData.value._meta.node_type
  }

  const buildEditorFields = () => {
    // empty editorFields.value array
    editorFields.value = []
    let collectionChoices = []
    if (props.nodeType == 'edge') {
      collectionChoices = store.edges
    } else {
      collectionChoices = store.vertices
    }

    editorFields.value.push({name: '_collection', label: "Collection", data_type: "string", required: true, choices: collectionChoices})
    editorFields.value.push({name: '_key', label: "Key", data_type: "string", required: true})

    if (props.nodeType == 'edge') {
      editorFields.value.splice(1, 0, {name: 'source', data_type: "string", label: "Source", value: props.modelValue['source'], required: true});
      editorFields.value.splice(2, 0, {name: 'target', data_type: "string", label: "Target", value: props.modelValue['target'], required: true});
    }

    // if we have collection config for the collection, add fields using collection config.
    if (fieldsData.value._collection) {
      if (collectionsConfig.value[fieldsData.value._collection]) {
        collectionsConfig.value[fieldsData.value._collection].fields.forEach((field: FieldSpecification) => {

          if (fieldsData.value[field.name] == undefined){
            fieldsData.value[field.name] = null
          }

          if (field.name == 'node_type') {
            // if node type field is present, add choices from nodeTypes.value
            field.choices = nodeTypeNames.value
          }

          editorFields.value.push(field)
        })
        console.log("Updated editor fields: ", editorFields.value)
      }
    }

    if (fieldsData.value.node_type) {
      // add fields from nodeTypes.value.fields for the current selected node into editorFields
      console.log("trying to add fields based on node type")
      console.log(fieldsData.value.node_type)
      nodeTypes.value[fieldsData.value.node_type].fields.forEach((field: FieldSpecification) => {
        editorFields.value.push(field)
      })
    }

    // if(fieldsData.value.node_type == "" || fieldsData.value.node_type == undefined)
    //   editorFields.value.push({name: 'label', data_type: "string", label: "Node Label"})
    // else {
    //   // add fields from nodeTypes.value.fields for the current selected node into editorFields
    //   console.log("trying to add fields based on node type")
    //   console.log(fieldsData.value.node_type)
    //   nodeTypes.value[fieldsData.value.node_type].fields.forEach(field => {
    //     editorFields.value.push(field)
    //   })
    // }
  }


  const save = async () => {
    if (extra_info.value) {
      console.log("have extra info")
      // add extra_info properties to fieldsData.value
      fieldsData.value = {...fieldsData.value, ...JSON.parse(extra_info.value)}
    }

    console.log("fieldsData on save", fieldsData.value)

    interface NodeData {
      _id: string
      _collection?: string
      _key?: string
      [x: string]: unknown  // allow extra fields
    }

    let nodeData: NodeData = {_id: "", ...fieldsData.value}
    nodeData._id = nodeData._collection + '/' + nodeData._key
    
    // Add edge type for edges
    if (props.nodeType == 'edge') {
      nodeData.type = selectedEdgeType.value
    }

    console.log("nodeData:", nodeData)
    delete nodeData._collection
    delete nodeData._key

    // TODO: Handle update here.
    let url = import.meta.env.VITE_API_BASE_URL + '/items';
    console.log(url)

    let method = "POST"
    if (props.mode == "update") {
      method = "PUT"
    }

    try {
      const response = await axios.request({url: url, method: method, data: nodeData})
      console.log(response)
      if (response.status == 201 || response.status == 200) {
        emit('update:modelValue', new GDENode(response.data))
        emit('save')
      }
    } catch (error){
      errorMessage.value = 'Error inserting/updating node - ' + error.response.statusText
    }

    // let postData = {
    //   graph_name: graphName.value,
    // axios.post(url, postData).then(response => {
    //   console.log(response)
    //   statusMessage.value = response.data
    //   statusMessage.value = '[' + response.status + ' - ' + response.statusText + '] ' +
    //     response.data
    // }).catch(error => {
    //   hasError.value = true
    //   console.log(error)
    //   statusMessage.value = '[' + error.response.status + ' - ' + error.response.statusText + '] ' +
    //     error.response.data.detail
    // })

    // emit('update:modelValue', fieldsData.value)
    // emit('save')
  }
</script>

<style>

</style>

