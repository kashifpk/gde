// Export all Vue Flow node types
export { default as DefaultNode } from './DefaultNode.vue'
export { default as PersonNode } from './PersonNode.vue'
export { default as OrganizationNode } from './OrganizationNode.vue'
export { default as IconNode } from './IconNode.vue'
export { default as ImageNode } from './ImageNode.vue'

// Node type registry for Vue Flow
export const nodeTypes = {
  defaultNode: () => import('./DefaultNode.vue'),
  personNode: () => import('./PersonNode.vue'),
  organizationNode: () => import('./OrganizationNode.vue'),
  iconNode: () => import('./IconNode.vue'),
  imageNode: () => import('./ImageNode.vue')
}