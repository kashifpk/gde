// Export all Vue Flow node types
import { markRaw } from 'vue'
import DefaultNode from './DefaultNode.vue'
import PersonNode from './PersonNode.vue'
import OrganizationNode from './OrganizationNode.vue'
import IconNode from './IconNode.vue'
import ImageNode from './ImageNode.vue'

export { DefaultNode, PersonNode, OrganizationNode, IconNode, ImageNode }

// Node type registry for Vue Flow - use markRaw to prevent reactivity issues
export const nodeTypes = {
  defaultNode: markRaw(DefaultNode),
  personNode: markRaw(PersonNode),
  organizationNode: markRaw(OrganizationNode),
  iconNode: markRaw(IconNode),
  imageNode: markRaw(ImageNode)
}