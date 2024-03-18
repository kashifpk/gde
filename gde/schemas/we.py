"Workflow Executor related schemas"


from typing import Literal, Any
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict

from we_worker.schemas import Execution as WorkerExecution

from . import DBFieldsMixin, DBRelationFieldsMixin
from ..db.models import NodeMetaMixin
# TODO: See if graph_info and tasks can be a single model, if not, it's ok too.
# Perhaps having them separate would be fine? As for graph_info we can ask for input and config before
# executing the workflow
# May be rename these? GraphInfo = WorkflowInfo, etc.


class GraphInfo(DBFieldsMixin, NodeMetaMixin):
    model_config = ConfigDict(extra="allow")
    _node_type: str = 'we-graph-info'

    name: str
    description: str = ""
    input: dict = {}
    output: dict = {}
    config: dict = {}


class Task(DBFieldsMixin, NodeMetaMixin):
    model_config = ConfigDict(extra="allow")
    _node_type: str = 'we-task'
    _schema_extra = {"executor": {"choices": ["python", "os", "subgraph"]}}

    name: str
    executor: Literal["python", "os", "subgraph"]
    call: str
    execute_async: bool = False
    plugins: dict = {}
    config: dict = {}
    input: dict = {}
    publish: dict = {}


class Transition(DBRelationFieldsMixin, NodeMetaMixin):
    model_config = ConfigDict(extra="allow")
    _node_type: str = 'we-transition'

    label: str | None = None
    condition: str | None = None


class TaskGraphInstance(DBFieldsMixin, NodeMetaMixin):
    """
    A record for graph execution request.

    Refers to a graph starting point (GraphInfo) and required input/config to run the graph.

    This serves as a starting point for graph execution which creates ExecutionStart, Execution
    and Next records/documents.
    """

    model_config = ConfigDict(extra="allow")
    _node_type: str = 'we-tgi'

    key_: str = Field(..., alias="_key")  # graph name
    name: str
    user_id: str | None = None
    task_graph_name: str
    config: dict = {}
    input: dict = {}

    # task_graph = relationship(GraphInfo, "task_graph_name", cache=False)


class ExecutionStart(DBFieldsMixin, NodeMetaMixin):

    model_config = ConfigDict(extra="allow")
    _node_type: str = 'we-execution-start'

    key_: str = Field(..., alias="_key")  # graph name
    label: str | None = None
    graph_name: str
    start_execution_id: str | None = None  # in case of subgraphs
    tgi_id: str
    timestamp: datetime
    state: str | None = None
    finished_timestamp: datetime | None = None
    input: dict = {}
    result: dict = {}
    context: dict = {}
    config: dict = {}

    # task_graph = relationship(GraphInfo, "graph_name", cache=False)


class Execution(WorkerExecution, DBFieldsMixin, NodeMetaMixin):
    _node_type: str = 'we-execution'


class Next(DBRelationFieldsMixin, NodeMetaMixin):

    model_config = ConfigDict(extra="allow")
    _node_type: str = 'we-next'

    key_: str = Field(None, alias="_key")
    condition: str | None = None
    label: str | None = None
