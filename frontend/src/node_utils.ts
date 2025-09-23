
// Nodes related functionality

// import NodeMetaInformation
import type { NodeMetaInformation, NodeType } from './type_defs.ts'
import { useAppStore } from "./stores/app.ts";

// Node class for storing node information and determining node meta information
export class GDENode {

    node_obj: object;
    _id: string;
    source?: string;
    target?: string;

    constructor(node_obj: object) {
        this.node_obj = JSON.parse(JSON.stringify(node_obj));  // deep copy and store passed object
        if (node_obj['_key']){
            delete node_obj['_key']
        }

        // clone node_obj into this
        for (let key in node_obj) {
            this[key] = node_obj[key];
        }
    }

    //property function id for returning node id
    get _collection(): string { // returns string
        if (this.node_obj['_id'] == "")
            return ""
        else
            return this.node_obj['_id'].split('/')[0];
    }

    get _key(): string {
        if (this.node_obj['_id'] == "")
            return ""
        else
            return this.node_obj['_id'].split('/')[1];
    }

    get _is_edge(): boolean {
        if (this.source)
            return true

        return false
    }

    get _meta(): NodeMetaInformation {
        const store = useAppStore()

        const meta_obj: NodeMetaInformation = {
            node_type: null,
            label: '',
            display_type: null,
            display_value: null
        }

        if (store.nodeTypes[this.node_obj['node_type']]) {
            const nodeType: NodeType = store.nodeTypes[this.node_obj['node_type']]
            meta_obj.node_type = this.node_obj['node_type']

            if (this[nodeType.label_field]){
                meta_obj.label = this[nodeType.label_field]
            }

            meta_obj.display_type = nodeType.default_display_type
            meta_obj.display_value = nodeType.default_display_value
        } else {
            meta_obj.label = this._id
        }

        return meta_obj
    }
}

