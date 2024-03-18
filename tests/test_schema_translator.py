from arango_orm.database import Database
import pytest

from gde.db import get_db
from gde.db.models import Link, Node
from gde.settings import get_settings
from gde.schemas.schema_translator import SchemaTranslator
from gde.schemas.we import GraphInfo, Task, Transition

from .fixtures import we_test_graph, we_test_schemas  # noqa: F401


def compare_objects(obj1, obj2, keys: list):
    for k in keys:
        assert getattr(obj1, k) == getattr(obj2, k)


def test_model_to_schema(we_test_graph: tuple[Node, Node, Node, Link, Link]):  # noqa F811
    n_gi, n_t1, n_t2, l_tr1, l_tr2 = we_test_graph

    translator = SchemaTranslator()

    gi_obj = translator.model_to_schema(n_gi, GraphInfo)

    assert isinstance(gi_obj, GraphInfo)
    compare_objects(gi_obj, n_gi, ["key_", "name"])


def test_detect_schema_from_model(we_test_graph: tuple[Node, Node, Node, Link, Link]):  # noqa F811
    n_gi, n_t1, n_t2, l_tr1, l_tr2 = we_test_graph

    translator = SchemaTranslator()

    gi_obj: GraphInfo = translator.model_to_schema(n_gi)
    assert isinstance(gi_obj, GraphInfo)
    compare_objects(gi_obj, n_gi, ["key_", "name"])

    t1_obj: Task = translator.model_to_schema(n_t1)
    assert isinstance(t1_obj, Task)
    compare_objects(t1_obj, n_t1, ["key_", "executor", "execute_async", "call"])

    t2_obj: Task = translator.model_to_schema(n_t2)
    assert isinstance(t2_obj, Task)
    compare_objects(t2_obj, n_t2, ["key_", "executor", "execute_async", "call"])

    tr1_obj: Transition = translator.model_to_schema(l_tr1)
    assert isinstance(tr1_obj, Transition)
    compare_objects(tr1_obj, l_tr1, ["key_", "label"])

    tr2_obj: Transition = translator.model_to_schema(l_tr2)
    assert isinstance(tr2_obj, Transition)
    compare_objects(tr2_obj, l_tr2, ["key_", "label"])


def test_schema_to_model(we_test_schemas: tuple[GraphInfo, Task, Task, Transition, Transition]):  # noqa F811
    gi, t1, t2, tr1, tr2 = we_test_schemas

    translator = SchemaTranslator()

    n_gi: Node = translator.schema_to_model(gi, Node)

    assert isinstance(n_gi, Node)
    compare_objects(n_gi, gi, ["key_", "name"])


def test_detect_model_from_schema(we_test_schemas: tuple[GraphInfo, Task, Task, Transition, Transition]):  # noqa F811
    gi, t1, t2, tr1, tr2 = we_test_schemas

    translator = SchemaTranslator()

    n_gi: Node = translator.schema_to_model(gi)

    assert isinstance(n_gi, Node)
    compare_objects(n_gi, gi, ["key_", "name"])

    n_t1: Node = translator.schema_to_model(t1)
    assert isinstance(n_t1, Node)
    compare_objects(t1, n_t1, ["key_", "executor", "execute_async", "call"])

    n_t2: Node = translator.schema_to_model(t2)
    assert isinstance(n_t2, Node)
    compare_objects(t2, n_t2, ["key_", "executor", "execute_async", "call"])

    l_tr1: Link = translator.schema_to_model(tr1)
    assert isinstance(l_tr1, Link)
    compare_objects(tr1, l_tr1, ["key_", "label"])

    l_tr2: Link = translator.schema_to_model(tr2)
    assert isinstance(l_tr2, Link)
    compare_objects(tr2, l_tr2, ["key_", "label"])
