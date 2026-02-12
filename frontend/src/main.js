import { createApp } from 'vue'
import { createPinia } from 'pinia'

// PrimeVue imports
import PrimeVue from 'primevue/config'
import Aura from '@primeuix/themes/aura'
import 'primeicons/primeicons.css'
import 'primeflex/primeflex.css'

// PrimeVue components - auto-imported via plugin but we register common ones
import Button from 'primevue/button'
import InputText from 'primevue/inputtext'
import Select from 'primevue/select'
import Dialog from 'primevue/dialog'
import Card from 'primevue/card'
import Toolbar from 'primevue/toolbar'
import Divider from 'primevue/divider'
import ToggleSwitch from 'primevue/toggleswitch'
import Panel from 'primevue/panel'
import IconField from 'primevue/iconfield'
import InputIcon from 'primevue/inputicon'
import SelectButton from 'primevue/selectbutton'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import Checkbox from 'primevue/checkbox'
import Tooltip from 'primevue/tooltip'
import Splitter from 'primevue/splitter'
import SplitterPanel from 'primevue/splitterpanel'
import Password from 'primevue/password'
import InputNumber from 'primevue/inputnumber'
import Textarea from 'primevue/textarea'

import App from './App.vue'
import router from './router'

// Initialize theme based on saved preference or system preference
const initializeTheme = () => {
  const saved = localStorage.getItem('gde-theme-preference')
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
  const isDark = saved === 'dark' || (!saved && prefersDark)
  if (isDark) {
    document.documentElement.classList.add('gde-dark')
  }
}
initializeTheme()

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(PrimeVue, {
  theme: {
    preset: Aura,
    options: {
      prefix: 'p',
      darkModeSelector: '.gde-dark',
      cssLayer: false
    }
  }
})

// Register PrimeVue components globally
app.component('Button', Button)
app.component('InputText', InputText)
app.component('Select', Select)
app.component('Dialog', Dialog)
app.component('Card', Card)
app.component('Toolbar', Toolbar)
app.component('Divider', Divider)
app.component('ToggleSwitch', ToggleSwitch)
app.component('Panel', Panel)
app.component('IconField', IconField)
app.component('InputIcon', InputIcon)
app.component('SelectButton', SelectButton)
app.component('DataTable', DataTable)
app.component('Column', Column)
app.component('Checkbox', Checkbox)
app.component('Splitter', Splitter)
app.component('SplitterPanel', SplitterPanel)
app.component('Password', Password)
app.component('InputNumber', InputNumber)
app.component('Textarea', Textarea)

// Register directives
app.directive('tooltip', Tooltip)

app.mount('#app')
