"""Pydantic schemas for various types of graphs"""

from typing import Literal

from pydantic import BaseModel, computed_field, ConfigDict, Field
from slugify import slugify


class DBFieldsMixin(BaseModel):
    key_: str = Field(None, alias="_key")
    rev_: str | None = Field(None, alias="_rev")


class DBRelationFieldsMixin(DBFieldsMixin):
    from_: str | None = Field(None, alias="_from")
    to_: str | None = Field(None, alias="_to")


class GraphSchema(BaseModel):

    graph_name: str

    # @field_validator('graph_name')
    # @classmethod
    # def graph_name_slugified(cls, v: str) -> str:
    #     return slugify(v)

    @computed_field
    @property
    def graph_key(self) -> str:
        return slugify(self.graph_name)

    nodes: dict = {}
    edges: dict = {}
    layouts: dict = {}


class NodeMetaInformation(BaseModel):

    node_type: str | None = None
    label: str | None = None
    display_type: Literal['color', 'icon', 'image'] | None = None
    display_value: str | None = None


class NodeResponseSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    id_: str = Field(..., alias="_id")
    # key_: str = Field(..., alias="_key")

    # meta_: NodeMetaInformation = Field(..., alias="_meta")
    # extra_info: dict = {}
    links_: list | None = Field([], alias="_links")

class NodeRequestSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    id_: str = Field(..., alias="_id")

    @property
    def _collection(self) -> str:
        return self.id_.split("/", 2)[0]

    @property
    def _key(self) -> str:
        return self.id_.split("/", 2)[1]


class LinkSchema(BaseModel):
    key_: str = Field(..., alias="_key")
    source: str
    target: str
    meta_: NodeMetaInformation = Field(..., alias="_meta")
    linked_node: NodeResponseSchema
