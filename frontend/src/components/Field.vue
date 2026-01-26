<style scoped>
/* Field component
 * Display and edit data
 * The actual component displayed is based on content type
 * model-value deals with just strings. It's upto the calling
 * component to convert to the appropriate type.
 */

.field-view {
  padding: 0.5rem 0.75rem;
  border: 1px solid transparent;
  border-radius: var(--p-border-radius);
  cursor: pointer;
  min-height: 2.5rem;
  display: flex;
  align-items: center;
}

.field-view:hover {
  background-color: var(--p-surface-100);
}

.field-input {
  width: 100%;
}
</style>

<template>

    <div v-if="displayMode=='view'" @click="switchToEditMode()" class="field-view">
      {{ fieldValue || '(empty)' }}
    </div>

    <div v-if="displayMode=='edit'" class="field-edit">
      <template v-if="props.contentType=='json'">
        <Codemirror
          v-model="fieldValue"
          @update:model-value="$emit('update:modelValue', fieldValue)"
          :style="{height: '200px'}"
          :extensions="codemirrorExtensions"
        />
      </template>
      <template v-if="props.contentType=='checkbox'">
        <Checkbox
          v-model="fieldValue"
          @update:model-value="$emit('update:modelValue', fieldValue)"
          :binary="true"
        />
      </template>
      <template v-if="supportedFields.includes($props.contentType) && !fieldsWithSpecialControls.includes($props.contentType)">
        <InputText
          v-if="props.choices.length == 0"
          ref="inputFieldRef"
          v-model="fieldValue"
          @input="$emit('update:modelValue', fieldValue)"
          @focus="onFocus()"
          @blur="onFocusLost()"
          class="field-input"
        />

        <Select
          v-if="props.choices.length > 0"
          v-model="fieldValue"
          :options="$props.choices"
          @update:model-value="$emit('update:modelValue', fieldValue)"
          class="field-input"
        />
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
    if (inputFieldRef.value != null) {
      // PrimeVue InputText exposes $el for the native input
      const inputEl = inputFieldRef.value.$el || inputFieldRef.value
      if (inputEl && inputEl.focus) {
        inputEl.focus()
      }
    }
  }

  const onFocusLost = () => {
    if (switchToViewModeOnLostFocus.value == true) {
      inputHasFocus.value = false
      displayMode.value = 'view'
    }
  }
</script>
