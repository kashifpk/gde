"""Basic Task Runner Implementation."""

import logging
import sys
import json

import pika

from we_worker.schemas import ExecutionResponseSchema

from ..settings import get_settings
from ..db.models import Node, Link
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
from .workflow_manager import WorkflowManager


class TaskRunner:
    """
    Task Runner.

    Responsible for receiving task requests in tasks_queue and using workflow manager to run
    various steps of the task graph. Also receives task results and uses workflow manager to
    determine next steps for the task graph.

    Task graph is meant for the overall rabbitmq communication related functionality while
    workflow manager handles the actual task graph traversal.
    """

    def __init__(self, db) -> None:
        self.db = db
        self.log = logging.getLogger("gde.TaskRunner")
        self.channel = None
        self.connection = None
        self.settings = get_settings()
        self.st = SchemaTranslator()

    def connect(self):
        """Connect to RabbitMQ and return connection and channel."""
        self.log.info("Connecting to broker ...")
        parameters = pika.URLParameters(self.settings.broker_url)
        connection = pika.BlockingConnection(parameters)

        channel = connection.channel()

        channel.exchange_declare(
            exchange=self.settings.exchange, exchange_type=self.settings.exchange_type, durable=True
        )
        self.channel = channel
        self.connection = connection

    def run_task(self, ch, method, properties, body):
        """
        Execute task according to specs in body.

        Currently body dict only contains task ID.

        Example:
            {
                "task_id": "my_demo_task"
            }
        """

        try:
            request: dict = json.loads(body)
            self.log.debug(request)

            task_id = request["task_id"]
        except Exception:  # ignore unknow requests
            ch.basic_ack(delivery_tag=method.delivery_tag)
            return

        tgi: TaskGraphInstance = self.st.model_to_schema(
            self.db.query(Node).by_key(task_id), TaskGraphInstance
        )

        self.log.debug(tgi.task_graph_name)
        self.log.debug(tgi.input)

        wm = WorkflowManager(self.db)
        wm.run_task_graph_instance(tgi)

        ch.basic_ack(delivery_tag=method.delivery_tag)
        # ch.basic_nack(delivery_tag=method.delivery_tag)

    def handle_result(self, ch, method, properties, body):
        """
        Handle result returned from worker and execute next step of task.

        usual body dict contains execution_id, status, data and errors keys.
        """
        er = ExecutionResponseSchema(**json.loads(body))

        self.log.info(f"handle_result called for execution: {er.execution_id}, status: {er.status}")
        ch.basic_ack(delivery_tag=method.delivery_tag)

        execution_obj: Execution = self.st.model_to_schema(
            self.db.query(Node).by_key(er.execution_id), Execution
        )

        wm = WorkflowManager(self.db)
        wm.execution_finished(execution_obj, er)

    def start(self):
        """Start handling task and result handling requests."""
        self.channel.basic_qos(prefetch_count=1)

        self.channel.queue_declare(self.settings.task_requests_queue, exclusive=False, durable=True, auto_delete=False)
        self.channel.queue_declare(self.settings.task_results_queue, exclusive=False, durable=True, auto_delete=False)

        self.channel.queue_bind(
            exchange=self.settings.exchange,
            queue=self.settings.task_requests_queue,
            routing_key=self.settings.task_request_routing_key,
        )
        self.log.debug(
            "Queue '%s' bound to exchange '%s'",
            self.settings.task_requests_queue,
            self.settings.exchange,
        )

        self.channel.queue_bind(
            exchange=self.settings.exchange,
            queue=self.settings.task_results_queue,
            routing_key=self.settings.task_result_routing_key,
        )
        self.log.debug(
            "Queue '%s' bound to exchange '%s'",
            self.settings.task_results_queue,
            self.settings.exchange,
        )

        self.log.info("Waiting for requests. To exit press CTRL+C")
        self.log.info("ready for business!")

        try:
            self.channel.basic_consume(
                queue=self.settings.task_requests_queue,
                on_message_callback=self.run_task,
                auto_ack=False,
            )

            self.channel.basic_consume(
                queue=self.settings.task_results_queue,
                on_message_callback=self.handle_result,
                auto_ack=False,
            )

            self.channel.start_consuming()
        # except pika.exceptions.StreamLostError:
        #     log.warning("Lost connection to rabbitmq, reconnecting ...")
        #     connection, channel = get_rabbitmq_connection_and_channel(
        #         exchange_name)

        except KeyboardInterrupt:
            # cleanup here.
            self.log.info("Exiting!")

            # close rabbitmq connection.
            self.channel.stop_consuming()
            self.connection.close()

            sys.exit(0)
