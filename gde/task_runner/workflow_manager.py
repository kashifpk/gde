"""Manage workflow execution related operations."""
from typing import Union
import traceback
import logging
from uuid import uuid4
from datetime import datetime
from copy import deepcopy

from we_worker.executors import executors_map
from we_worker.schemas import ExecutionResponseSchema
from we_worker.utils import code_exec

from ..db.models import Node, Link, GeneralGraph
from ..schemas.schema_translator import SchemaTranslator
from ..schemas.we import (
    GraphInfo,
    Task,
    Transition,
    TaskGraphInstance,
    ExecutionStart,
    Execution,
    Next,
)

from ..utils.dict_object import to_object
from .plugin_executor import PluginExecutor
from .lookup import translate_expr


class WorkflowManager:
    """
    Workflow Manager.

    Responsible for running task graphs by following steps in the graph.

    Based on the results received it tries to evaluate what next steps/tasks need to be executed and
    executes them either inline or via celery depending on the step configuration. Worker results are
    received by task runner and then get passed to workflow manager for interpretation.
    """
    def __init__(self, db) -> None:
        self.db = db
        self.log = logging.getLogger("gde.WorkflowManager")
        self.context = None
        self.current_node = None
        self.last_response = None
        self.st = SchemaTranslator()
        self.user_graph = None

    def make_context(self, task: TaskGraphInstance | Task) -> dict:
        config = self.get_task_config(task)
        d_input = deepcopy(task.input)

        # For subgraph tasks, input might need to be translated.
        if isinstance(task, Task):
            config = {k: translate_expr(v, self.context) for k, v in config.items()}
            d_input = {k: translate_expr(v, self.context) for k, v in d_input.items()}

        context = {"input": d_input, "config": config}

        return context

    def load_context(self, execution_id=None, start_node=None):
        """Get context from start node or execution id of start node and add any relevant data to context."""
        if execution_id is None and start_node is None:
            raise RuntimeError("Must provide either start node or execution ID to load context")

        if start_node is None:
            start_node: ExecutionStart = self.st.model_to_schema(
                self.db.query(Node).by_key(execution_id), ExecutionStart
            )

        self.context = to_object(start_node.context)

    def get_task_config(self, task: TaskGraphInstance | Task) -> dict:
        config = {}
        key = None
        if isinstance(task, TaskGraphInstance):
            key = task.task_graph_name

        elif isinstance(task, Task):
            # Get task graph and it's config
            key = task.call

        gi: GraphInfo = self.st.model_to_schema(self.db.query(Node).by_key(key), GraphInfo)
        config = deepcopy(gi.config)

        if task.config:
            config.update(task.config)

        return config

    @property
    def previous_execution(self) -> Union[Execution, ExecutionStart]:
        if isinstance(self.current_node, Transition):
            return self.current_execution

        if isinstance(self.current_node, Execution):
            e_graph = GeneralGraph(connection=self.db)
            e_graph.expand(self.current_node, depth=1, direction="inbound")

            if "next" not in self.current_node._relations:
                self.log.warning(
                    f"Execution {self.current_node} has no transition back to previous step."
                )
                return None

            node_obj: Node = self.current_node._relations["next"][0]._next
            if node_obj.meta_.node_type == "we-execution":
                return Execution(**node_obj.model_dump(by_alias=True))
            else:
                return ExecutionStart(**node_obj.model_dump(by_alias=True))

    def get_execution(self, step_name: str) -> Execution:
        "Get execution by step name"
        pass

    def run_task_graph_instance(self, tgi: TaskGraphInstance):
        self.user_graph = tgi.user_graph
        es = self.init_graph(tgi)
        self.log.info(f"Initialized {es.graph_name} ({es.key_})")

        self.run_next_tasks(es)

    def init_graph(
        self, task: Task | TaskGraphInstance, start_execution_id: str | None = None
    ) -> ExecutionStart:
        """Create new execution start based on task graph instance"""
        if isinstance(task, Task):
            graph_name = task.call

        elif isinstance(task, TaskGraphInstance):
            graph_name = task.task_graph_name

        context = self.make_context(task)

        es = ExecutionStart(
            _key=uuid4().hex,
            label=task.name,
            graph_name=graph_name,
            tgi_id=task.key_,
            start_execution_id=start_execution_id,
            timestamp=datetime.now(),
            state="running",
            input=context["input"],
            output={},
            context=context,
            config=context["config"],
            # node related fields
            user_graph=task.user_graph,
        )

        node_obj: Node = self.st.schema_to_model(es)
        self.db.add(node_obj)
        self.log.info(f"Execution ID: {es.key_}")

        return es

    def get_step_from_execution(self, execution: ExecutionStart | Execution) -> GraphInfo | Task:
        """
        Return corresponding graph step.

        Gets step that can be expanded to get next step irrespective of execution being
        start execution or not.
        """
        step = None
        key = None
        if isinstance(execution, ExecutionStart):
            if execution.state == "finished":
                # It's a subgraph so get step name from parent graph
                key = execution.tgi_id

            else:
                key = execution.graph_name

        elif isinstance(execution, Execution):
            key = execution.graph_step_name

        step = self.st.model_to_schema(self.db.query(Node).by_key(key))

        return step

    def should_run_transition(self, transition: Transition) -> bool:
        """Determine if transition should be followed. Usually decision is based on condition."""
        if transition.condition:
            self.current_node = transition
            ce_globals = {"ctx": self.context}
            ce_locals = {
                "previous_execution": self.previous_execution,
                "current_execution": self.current_execution,
                "get_execution": self.get_execution,
            }

            resolved_condition_exp = translate_expr(transition.condition, self.context)
            return code_exec(resolved_condition_exp, globals=ce_globals, locals=ce_locals)

        return True

    def run_next_tasks(self, execution: ExecutionStart | Execution) -> list:
        """
        Run next tasks for a task.

        Create executions and run them for all next steps of provided step if
        transition condition is met.
        """
        step = self.get_step_from_execution(execution)
        start_node_key = None
        if isinstance(execution, ExecutionStart):
            # TODO: If it's a subgraph and it's complete, run tasks next for the parent graph.
            if execution.state == "finished" and execution.start_execution_id:
                self.load_context(execution_id=execution.start_execution_id)
                start_node_key = execution.start_execution_id
            else:
                self.load_context(start_node=execution)
                start_node_key = execution.key_
                execution.state = "running"
                self.db.update(self.st.schema_to_model(execution))

        else:
            self.load_context(start_node=execution.start_node)
            start_node_key = execution.start_execution_id

        graph = GeneralGraph(connection=self.db)
        step_node = self.st.schema_to_model(step)
        graph.expand(step_node, depth=1, direction="outbound")

        next_executions = []

        for transition_edge in step_node._relations.get("links", []):
            # Check transition conditions here.
            transition = Transition(**transition_edge.model_dump(by_alias=True))
            self.current_execution = execution
            if not self.should_run_transition(transition):
                self.log.debug(f"Ignoring transition [{transition.label}] as condition not met.")
                continue

            task = Task(**transition_edge._next.model_dump(by_alias=True))
            execution_to = self.create_execution(task, start_node_key)
            # Graph Linkages
            e_condition = None
            if transition.condition:
                e_condition = translate_expr(transition.condition, self.context)

            e_next = graph.relation(
                self.st.schema_to_model(execution),
                self.st.schema_to_model(Next(condition=e_condition, label=transition.label)),
                self.st.schema_to_model(execution_to)
            )
            self.db.add(e_next)

            next_executions.append(execution_to)

        if not next_executions:
            # See if all leaf steps for the task graph have completed and mark the
            # graph as finished.
            self.log.info(f"Step {step_node._key} has no transitions to next steps.")

            if self.task_graph_completed(start_node_key):
                es: ExecutionStart = self.st.model_to_schema(
                    self.db.query(Node).by_key(start_node_key), ExecutionStart
                )
                # es = self.db.query(ExecutionStart).by_key(start_node_key)
                es.state = "finished"
                es.finished_timestamp = datetime.now()

                # Set output if present
                if es.task_graph.output:
                    self.log.info(f"Setting graph result for graph {es.graph_name}.")
                    output = {}
                    for k, v in es.task_graph.output.items():
                        try:
                            t_expr = translate_expr(v, self.context)
                            result = code_exec(t_expr)

                            output[k] = result
                        except Exception as exp:
                            self.log.error(
                                f"Error parsing output expression {k}\n{exp.__class__.__name__}: {str(exp)}"
                            )
                            self.log.error(traceback.format_exc())

                    es.result = output

                es_node: Node = self.st.schema_to_model(es)
                self.db.update(es_node)
                self.log.info(f"Task graph {es.graph_name} ({es._id}) has completed!")

                # See if this is a subgraph and run next steps
                es_node._relations = {}
                graph.expand(es_node, direction="inbound", depth=1)
                if "next" in es_node._relations:
                    self.run_next_tasks(es)

            return

        # We run executions after adding all executions so we can determine graph completion
        # by traversing all executions and making sure they have finished to consider the
        # task grpah finished.
        for ne in next_executions:
            self.execute_execution(ne)

    def create_execution(self, step: Task, execution_start_key) -> ExecutionStart | Execution:
        # If step is sub-graph create ExecutionStart object
        if step.executor == "subgraph":
            self.load_context(execution_id=execution_start_key)
            return self.init_graph(step, start_execution_id=execution_start_key)

        if step.executor == "plugin":
            resolved_call = step.call
        else:
            resolved_call = translate_expr(step.call, self.context, self.last_response)

        e = Execution(
            _key=uuid4().hex,
            label=step.name,
            timestamp=datetime.now(),
            start_execution_id=execution_start_key,
            graph_step_name=step.key_,
            executor=step.executor,
            execute_async=step.execute_async,
            plugins=step.plugins,
            call=resolved_call,
            input=step.input,  # TODO: Resolve lookups.
            state="requested",

        )

        self.db.add(self.st.schema_to_model(e))
        return e

    def execute_execution(self, e: ExecutionStart | Execution) -> None:
        self.log.debug(f"Requesting execution for {e.key_}")

        self.current_node = e
        self.current_execution = e

        if isinstance(e, ExecutionStart):  ## It is a subgraph
            self.run_next_tasks(e)
            return

        e.state = "running"
        self.db.update(self.st.schema_to_model(e))

        ex_dict = e.model_dump(by_alias=True)
        if e.executor == "plugin":
            pe = PluginExecutor(wm=self)
            r = pe.execute(ex_dict)
            self.execution_finished(e, r)

        else:
            if e.execute_async is False:
                start_node: ExecutionStart = self.st.model_to_schema(
                    self.db.query(Node).by_key(e.start_execution_id), ExecutionStart
                )
                context = start_node.context
                executor = executors_map[e.executor](context=context)
                r = executor.execute(ex_dict)
                self.execution_finished(e, r)

            else:
                self.log.info(f"Sending task for execution: {ex_dict}")
                # TODO: Update this after setting up celery properly.
                # weapp.celery_app.send_task("we.worker", [ex_dict])

    def execution_finished(self, execution: Execution, response: ExecutionResponseSchema) -> None:
        """Called by executors to indicate that execution has finished running."""
        self.log.debug(f"Execution finished for {execution.graph_step_name} ({execution.key_})")
        self.user_graph = execution.user_graph

        if response.status == "success":
            self.mark_execution_successful(execution, response.data)

        elif response.status == "failure":
            self.mark_execution_failed(execution, response.errors)

        self.last_response = response

        # See if we need to publish anything.
        task: Task = self.st.model_to_schema(
            self.db.query(Node).by_key(execution.graph_step_name), Task
        )

        if task.publish:
            start_execution: ExecutionStart = self.st.model_to_schema(
                self.db.query(Node).by_key(execution.start_execution_id,), ExecutionStart
            )

            if "data" not in start_execution.context:
                start_execution.context["data"] = {}

            for k, v in task.publish.items():
                try:
                    t_expr = translate_expr(v, self.context, response)
                except Exception:
                    self.log.error(f"Error processing publish expression {k}")
                    self.log.error(traceback.format_exc())

                try:
                    v_resolved = code_exec(t_expr)
                except NameError:
                    # self.log.warning(
                    #     f"Resolved publish expression {k} is not a code expression."
                    # )
                    # self.log.warning(traceback.format_exc())
                    v_resolved = t_expr

                start_execution.context["data"][k] = v_resolved

            self.db.update(self.st.schema_to_model(start_execution))
            self.load_context(start_node=start_execution)

        # Run next steps here.
        self.run_next_tasks(execution)

    def mark_execution_successful(self, execution: Execution, result: dict) -> None:
        "Set success result of an execution"
        execution.state = "finished"
        execution.status = "success"
        execution.result = result
        self.db.update(self.st.schema_to_model(execution))

    def mark_execution_failed(self, execution: Execution, errors: list) -> None:
        "Set failed result of an execution"
        execution.state = "finished"
        execution.status = "failed"
        execution.errors = errors
        self.db.update(self.st.schema_to_model(execution))

    def task_graph_completed(self, start_execution_id: str) -> bool:
        aql = f"""
        FOR v IN 1..25 OUTBOUND '{Node.__collection__}/{start_execution_id}' GRAPH 'general_graph'
            FILTER v.state != 'finished'
            RETURN {{key: v._key, step: v.graph_step_name, state: v.state}}"""

        # r = self.db.aql.execute(aql)
        # breakpoint()
        incomplete_steps = list(self.db.aql.execute(aql))

        if incomplete_steps:
            return False

        return True
