"""Utility code for task runner and management related stuff."""

import logging
import uuid
import json
import typing
from copy import deepcopy

import pika

from ..settings import get_settings

log = logging.getLogger(__name__)


class BrokerConnection(object):
    """Handle broker connection, channel and queues etc."""

    def __init__(self, broker_url):
        """Create a connection to the broker."""
        log.info("Connecting to broker ...")
        parameters = pika.URLParameters(broker_url)
        connection = pika.BlockingConnection(parameters)

        channel = connection.channel()

        # channel.exchange_declare(exchange=exchange, exchange_type="topic")
        self.channel = channel
        self.connection = connection

    def close(self):
        self.connection.close()


def run_task_graph(task_id):
    """Send task run request to rabbitmq queue for incoming tasks."""

    settings = get_settings()

    breakpoint()
    bc = BrokerConnection(settings.broker_url)
    log.info("Broker object created")
    bc.channel.exchange_declare(
        exchange=settings.exchange, exchange_type=settings.exchange_type, durable=True
    )
    bc.channel.confirm_delivery()

    log.info(f"Sending task request: {task_id}")
    try:
        bc.channel.basic_publish(
            exchange=settings.exchange,
            routing_key=settings.task_request_routing_key,
            body=json.dumps({"task_id": task_id}),
            properties=pika.BasicProperties(
                content_type="text/plain", delivery_mode=pika.DeliveryMode.Persistent
            ),  # make message persistent
            mandatory=True
        )
    except pika.exceptions.UnroutableError:
        log.error("Failed to send task request to broker")
        bc.close()
        return False

    bc.close()
    return True
