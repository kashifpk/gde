import { test as originalTest } from 'vitest'
import type { NodeTypesMap } from '../gde/js/type_defs'

interface GDEFixtures {
  nodeTypes: NodeTypesMap
}

export const test = originalTest.extend<GDEFixtures>({
  nodeTypes: async ({}, use) => {
    const n: NodeTypesMap = {
      'person': {
        _key: "person",
        _rev: "abcsdfew",
        label_field: "name",
        is_edge: false,
        default_display_type: "color",
        default_display_value: "yellow",
        fields: [
            {name: "name", data_type: "string"}
        ]
      }
    }

    await use(n)
  }
})
