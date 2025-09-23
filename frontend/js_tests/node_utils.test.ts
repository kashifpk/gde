import { expect, expectTypeOf, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { createTestingPinia } from '@pinia/testing'

import { useStore } from '../gde/js/store'
import { GDENode } from '../gde/js/node_utils'
import type { NodeMetaInformation } from '../gde/js/type_defs'

import { test } from './fixtures'


const DummyComponent = {
  template: '<p>{{ msg }}</p>',
  props: ['msg']
}

test('GDE node creation works', () => {

  const node_obj = {
    "_id": "nodes/test",
  }

  const node: GDENode = new GDENode(node_obj)

  expectTypeOf(node._id).toBeString()
  expect(node._id).toBe("nodes/test")
  expect(node._id).toMatchSnapshot()

  expect(node._collection).toBe("nodes")
  expect(node._collection).toMatchSnapshot()

  expect(node._key).toBe("test")
  expect(node._key).toMatchSnapshot()
})

test('Node _meta with no node_type set', ({ nodeTypes }) => {
  mount(DummyComponent, {
    global: {
      plugins: [createTestingPinia({createSpy: vi.fn})],
    }
  })
  const store = useStore()
  store.nodeTypes = nodeTypes

  const node_obj = {
    "_id": "nodes/test",
  }

  const node: GDENode = new GDENode(node_obj)

  expectTypeOf(node._meta).toMatchTypeOf(<NodeMetaInformation>{})
  expect(node._meta.node_type).toBeNull()
})

test('Node _meta with node_type set', ({ nodeTypes }) => {
  mount(DummyComponent, {
    global: {
      plugins: [createTestingPinia({createSpy: vi.fn})],
    }
  })
  const store = useStore()
  store.nodeTypes = nodeTypes

  const node_obj = {
    "_id": "nodes/test",
    "node_type": "person",
    "name": "Foo Bar"
  }

  const node: GDENode = new GDENode(node_obj)

  expectTypeOf(node._meta).toMatchTypeOf(<NodeMetaInformation>{})
  expect(node._meta.node_type).toBe("person")
  expect(node._meta.label).toBe("Foo Bar")
  expect(node._meta.display_type).toBe("color")
  expect(node._meta.display_value).toBe("yellow")
})
