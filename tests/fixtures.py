from typing import Any, Generator
from arango_orm.database import Database
import pytest
from pydantic import BaseModel, Field
from arango_orm import Collection, Relation

from gde.db import get_db
from gde.db.models import NodeType, Node, Link, NodeMetaInformation, GeneralGraph
from gde.schemas.we import GraphInfo, Task, Transition, ExecutionStart, Execution, Next


gi_dict = dict(_key="tg-gi", user_graph="test", name="Test graph")
t1_dict = dict(
    _key="tg-t1",
    user_graph="test",
    name="Task 1",
    executor="python",
    call="print('hello')",
    execute_async=True,
)
t2_dict = dict(
    _key="tg-t2",
    user_graph="test",
    name="Task 2",
    executor="python",
    call="print('Good bye')",
    execute_async=False,
)
l1_dict = dict(
    _key="tg-tr1",
    label="to first step",
    user_graph="test",
)
l2_dict = dict(
    _key="tg-tr2",
    label="to second step",
    user_graph="test",
)


@pytest.fixture()
def we_test_schemas() -> Generator[tuple[GraphInfo, Task, Task, Transition, Transition], Any, None]:
    gi = GraphInfo(**gi_dict)
    t1 = Task(**t1_dict)
    t2 = Task(**t2_dict)
    l1 = Transition(**l1_dict)
    l2 = Transition(**l2_dict)

    objs_tuple: tuple[GraphInfo, Task, Task, Transition, Transition] = (gi, t1, t2, l1, l2)

    yield objs_tuple


@pytest.fixture()
def we_test_graph() -> Generator[tuple[Node, Node, Node, Link, Link], Any, None]:
    db: Database = get_db()
    graph = GeneralGraph(connection=db)

    gi = Node(_meta=NodeMetaInformation(node_type=GraphInfo._node_type.default), **gi_dict)
    t1 = Node(_meta=NodeMetaInformation(node_type=Task._node_type.default), **t1_dict,)
    t2 = Node(_meta=NodeMetaInformation(node_type=Task._node_type.default), **t2_dict)
    l1 = Link(_meta=NodeMetaInformation(node_type=Transition._node_type.default), **l1_dict)
    l2 = Link(_meta=NodeMetaInformation(node_type=Transition._node_type.default), **l2_dict)

    graph.relation(gi, l1, t1)
    graph.relation(t1, l2, t2)

    objs_tuple: tuple[Node, Node, Node, Link, Link] = (gi, t1, t2, l1, l2)
    for d_obj in objs_tuple:
        db.add(d_obj, if_present="ignore")

    yield objs_tuple

    for d_obj in objs_tuple:
        db.delete(d_obj)


# @pytest.fixture()
# def test_graph():
#     gi = GraphInfo(
#         name="Test graph",
#         input={"test_key": "test_value"}
#     )

#     t1 = Task(
#         name="Task 1",
#         executor='python',
#         call="print('hello')",
#         execute_async=True
#     )

#     t2 = Task(
#         name="Task 2",
#         executor='python',
#         call="print('Good bye')",
#         execute_async=True
#     )

#     tr1 = Transition(_key="tr1", _from=gi, _to=t1)
#     tr2 = Transition(_key="tr2", _from=t1, _to=t2)

#     yield (gi, t1, t2, tr1, tr2)
