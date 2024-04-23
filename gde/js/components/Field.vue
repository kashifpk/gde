<style scoped>
/* Field component
 * Display and edit data
 * The actual component displayed is based on content type
 * model-value deals with just strings. It's upto the calling
 * component to convert to the appropriate type.
 */




</style>

<template>

    <div v-if="displayMode=='view'" @click="switchToEditMode()">
      {{ fieldValue }}
    </div>

    <div v-if="displayMode=='edit'">
      <template v-if="props.contentType=='json'">
        <Codemirror
          v-model="fieldValue"
          @update:model-value="$emit('update:modelValue', fieldValue)"
          :style="{height: '200px'}"
          :extensions="codemirrorExtensions"
        />
      </template>
      <template v-if="props.contentType=='checkbox'">
        <input type="checkbox"
          v-model="fieldValue"
          @update:model-value="$emit('update:modelValue', fieldValue)"
           />
      </template>
      <template v-if="supportedFields.includes($props.contentType) && !fieldsWithSpecialControls.includes($props.contentType)">
        <v-text-field v-if="props.choices.length == 0"
          density="compact"
          ref="inputFieldRef"
          v-model="fieldValue"
          @input="$emit('update:modelValue', fieldValue)"
          @focusin="onFocus()"
          @focusout="onFocusLost()"
          />

        <v-select v-if="props.choices.length > 0"
          density="compact"
          v-model="fieldValue"
          :items="$props.choices"
          @update:model-value="$emit('update:modelValue', fieldValue)">
        </v-select>
      </template>
    </div>



</template>

<script setup lang="ts">
  import { onMounted, ref, nextTick} from "vue"
  import { Codemirror } from "vue-codemirror"
  import { json } from "@codemirror/lang-json"
  import { oneDark } from "@codemirror/theme-one-dark"
  const codemirrorExtensions = [json(), oneDark]

  const supportedFields = ['text', 'json', 'python', 'image', 'color', 'icon', 'checkbox']
  const fieldsWithSpecialControls = ['json', 'checkbox']
  const emit = defineEmits(['update:modelValue', 'enterKeyPressed'])
  const props = defineProps({
    modelValue: {
      type: String,
      required: true
    },
    contentType: {
      type: String,
      default: "text",
      // validator(value: string, props) {
      //   // The value must match one of these strings
      //   return supportedFields.includes(value)
      // }
    },
    initialMode: {
      type: String,
      default: "view"
    },
    choices: {  // choices array, if present makes the field a drop down
      type: Array,
      default: []
    },
    required: {
      type: Boolean,
      default: false
    }
  })

  const displayMode = ref("view")
  const inputHasFocus = ref(false)
  const inputFieldRef = ref()
  const switchToViewModeOnLostFocus = ref(true)
  const fieldValue = ref("")



  onMounted(() => {
    displayMode.value = props.initialMode
    if (props.initialMode != 'view') {
      switchToViewModeOnLostFocus.value = false
    }
    fieldValue.value = props.modelValue
  })

  const onFocus = () => {
    inputHasFocus.value = true
  }

  const switchToEditMode = async () => {
    if (displayMode.value == 'edit') {
      return
    }

    displayMode.value = 'edit'
    await nextTick()
    // console.log(inputFieldRef.value)
    if (inputFieldRef.value != null)
      inputFieldRef.value.focus()
  }

  const onFocusLost = () => {
    if (switchToViewModeOnLostFocus.value == true) {
      inputHasFocus.value = false
      displayMode.value = 'view'
    }
  }
</script>
