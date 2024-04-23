from typing import Any

from pydantic import BaseModel
from arango.exceptions import DocumentGetError
from arango_orm import Database, Collection

from .dict_list_tools import dict_set_if_none_or_missing
from .import_utils import import_module
from ..db.gde_models import NodeType, CollectionConfig
from ..db.general_models import Node, Link
from ..schemas import NodeMetaInformation, NodeResponseSchema, LinkSchema, NodeRequestSchema


class CollectionInfoModel(BaseModel):
    name: str
    is_edge: bool = False
    collection_schema: Any = None


class NodeManager:
    "Manage operations on node like post-processing after db-fetch etc"

    IGNORE_FIELDS = {"rev_", "_id", "label", "node_type", "user_graph"}
    FIELD_TRANSLATIONS = {"source": "_from", "target": "_to"}

    def __init__(self, db: Database) -> None:
        self.db: Database = db
        self._collection_map: dict[str, CollectionInfoModel] = {}
        self._vertex_collections = []
        self._edge_collections = []

    @property
    def collections_map(self) -> dict:
        if not self._collection_map:
            db_collections = self.db._db.collections()
            collections_configs: dict[str, CollectionConfig] = {
                cc.key_: cc for cc in self.db.query(CollectionConfig).all()
            }
            for db_col in db_collections:
                if db_col["system"] is True:
                    continue

                self._collection_map[db_col["name"]] = CollectionInfoModel(
                    name=db_col["name"], is_edge=db_col["type"] == "edge"
                )
                # See if the collection has a Collection config
                if db_col["name"] in collections_configs:
                    schema_fqmn = collections_configs[db_col["name"]].fields_schema
                    schema = import_module(schema_fqmn)
                    self._collection_map[db_col["name"]].collection_schema = schema

        return self._collection_map

    @property
    def vertex_collections(self) -> list[str]:
        if not self._vertex_collections:
            self._vertex_collections = [
                col for col in self.collections_map if not self.collections_map[col].is_edge
            ]

        return self._vertex_collections

    @property
    def edge_collections(self) -> list[str]:
        if not self._edge_collections:
            self._edge_collections = [
                col for col in self.collections_map if self.collections_map[col].is_edge
            ]

        return self._edge_collections

    def _make_item_dict(self, item: NodeRequestSchema) -> dict:
        item_dict = item.model_dump(by_alias=True, mode="json")
        item_dict["_key"] = item._key

        return item_dict

    def _post_process_item_dict(self, item_dict: dict) -> dict:
        "Do key translations and other post process operations before an item dict can be returned."
        for k, v in self.FIELD_TRANSLATIONS.items():
            if v in item_dict:
                item_dict[k] = item_dict.pop(v)

        return item_dict

    def make_item_object(self, item: NodeRequestSchema) -> Collection | None:
        # check if collection is a general collection (node or link)
        item_obj = None
        item_dict = self._make_item_dict(item)
        collection_name = item._collection

        # TODO: Later only do translations based on collection type. e.g, _to and _from should only be
        # done for edges.
        for k, v in self.FIELD_TRANSLATIONS.items():
            if k in item_dict:
                item_dict[v] = item_dict.pop(k)

        if collection_name == Node.__collection__:
            item_obj = Node(**item_dict)
        elif collection_name == Link.__collection__:
            item_obj = Link(**item_dict)
        elif collection_name in self.collections_map:
            # create object from schema
            if self.collections_map[collection_name].collection_schema:
                item_obj = self.collections_map[collection_name].collection_schema(**item_dict)

        return item_obj

    def get_item(self, item_id: str) -> dict | None:
        try:
            item_dict = self.db._db.document(item_id)
            if item_dict is None:
                return None

        except DocumentGetError:
            return None

        item_dict = NodeRequestSchema(**item_dict)

        item_obj = self.make_item_object(item_dict)

        if item_obj:
            # if we have an item object then use it's model_dump to generate new
            # item dict (so validators and other processing on model class is applied.)
            item_dict = item_obj.model_dump(mode="json", by_alias=True)
            item_dict["_id"] = item_obj.id_
        else:
            item_dict = self._make_item_dict(item_dict)

        return item_dict

    def add_item(self, item: NodeRequestSchema) -> dict:
        # check if collection is a general collection (node or link)
        item_obj = self.make_item_object(item)

        if item_obj is None:
            collection_name, item_key = item.id_.split("/", 2)
            # Just insert the document without going through orm validation
            item_dict = self._make_item_dict(item)
            doc: dict = self.db._db.insert_document(item._collection, item_dict)

            item_dict.update(doc)
            item_dict["_id"] = doc["_id"]

            return self._post_process_item_dict(item_dict)

        else:
            self.db.add(item_obj)
            item_dict = item_obj.model_dump(by_alias=True, mode="json")
            item_dict["_id"] = item_obj.id_

            return self._post_process_item_dict(item_dict)

    def update_item(self, item: NodeRequestSchema) -> dict:
        # check if collection is a general collection (node or link)
        item_obj = self.make_item_object(item)

        if item_obj is None:
            item_dict = self._make_item_dict(item)
            doc: dict = self.db._db.replace_document(item_dict, return_new=True)

            item_dict.update(doc)
            item_dict["_id"] = doc["_id"]

            return self._post_process_item_dict(item_dict)

        else:
            self.db.update(item_obj, merge=False)
            item_dict = item_obj.model_dump(by_alias=True, mode="json")
            item_dict["_id"] = item_obj.id_

            return self._post_process_item_dict(item_dict)

    def delete_item(self, item: str | NodeRequestSchema) -> None:

        if isinstance(item, str):
            item = NodeRequestSchema(_id=item)

        item_obj = self.make_item_object(item)

        if item_obj is None:
            self.db._db.delete_document(item.id_)
        else:
            # If item's collection has schema, use collection's delete to trigger events etc.
            self.db.delete(item_obj)

        # Delete any linked edges if item is a vertex
        if item._collection in self.vertex_collections:
            # TODO: Once arango-orm has anonymous graph traversals, use that to get edges if more performant
            for edge_collection in self.edge_collections:
                aql = "FOR rec IN @@collection FILTER rec._from == @from OR rec._to == @to REMOVE rec IN @@collection"
                self.db.aql.execute(aql, bind_vars={"@collection": edge_collection, "from": item.id_, "to": item.id_})

    def post_process(self, node: Node | Link) -> dict:
        n_dict = node.model_dump(mode="json", by_alias=True, exclude=self.IGNORE_FIELDS)
        if n_dict.get("_meta", {}) is None:
            n_dict["_meta"] = {}

        node.meta_ = node.meta_ or NodeMetaInformation(**n_dict.get("_meta", {}))
        n_dict["_meta"] = node.meta_.model_dump(mode="json")

        if isinstance(node, Link):
            n_dict["source"] = n_dict["_from"].removeprefix(Node.__collection__ + "/")
            n_dict["target"] = n_dict["_to"].removeprefix(Node.__collection__ + "/")
            del n_dict["_from"]
            del n_dict["_to"]

        if node.meta_.node_type:
            # lookup node type
            node_type: NodeType = self.node_types.get(node.meta_.node_type, None)
            if node_type:
                if node_type.label_field in n_dict:
                    # Set labe if label field exists in data
                    dict_set_if_none_or_missing(
                        n_dict, ["_meta", "label"], n_dict[node_type.label_field]
                    )

                dict_set_if_none_or_missing(
                    n_dict, ["_meta", "display_type"], node_type.default_display_type
                )
                dict_set_if_none_or_missing(
                    n_dict, ["_meta", "display_value"], node_type.default_display_value
                )
        else:
            dict_set_if_none_or_missing(n_dict, ["_meta", "label"], node._key)

        if hasattr(node, "_relations"):
            # class LinkSchema(BaseModel):
            #     key_: str = Field(..., alias="_key")
            #     from_: str = Field(..., alias="_from")
            #     to_: str = Field(..., alias="_to")
            #     meta_: NodeMetaInformation = Field(..., alias="_meta")
            #     linked_node: NodeResponseSchema
            n_dict["_links"] = []
            for k, links in node._relations.items():
                for link in links:
                    if link.meta_ is None:
                        link.meta_ = NodeMetaInformation()

                    linked_node = link._next
                    if linked_node.meta_ is None:
                        linked_node.meta_ = NodeMetaInformation()

                    ls_d = dict(
                        _key=link._key,
                        source=link._from.split("/")[-1],
                        target=link._to.split("/")[-1],
                        _meta=link.model_dump()["meta_"],
                        linked_node=NodeResponseSchema(
                            **linked_node.model_dump(
                                mode="json", by_alias=True, exclude=self.IGNORE_FIELDS
                            )
                        ),
                    )
                    link_obj = LinkSchema(**ls_d)
                    n_dict["_links"].append(link_obj.model_dump(mode="json", by_alias=True))

        return n_dict
