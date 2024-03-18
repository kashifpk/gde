"""WE Plugin executor."""

import logging
import traceback

from we_worker.schemas import ExecutionResponseSchema
from we_worker.utils import code_exec

from ..schemas.we import Execution


class PluginExecutor:
    def __init__(self, wm):
        """Plugin executor gets instance of WorkflowManager."""
        self.wm = wm
        self.log = logging.getLogger("we." + self.__class__.__name__)

    def get_plugin_instance(self, code_line):
        """
        Get plugin from plugin import code line.

        Code line example:

            from we_plugins_arango_storage import ArangoStorage\nArangoStorage
        """
        PluginClass = code_exec(code_line)

        return PluginClass(self.wm)

    def execute(self, execution: Execution) -> ExecutionResponseSchema:
        self.log.info(f"Executing plugin {execution.graph_step_name} ({execution._key})")

        try:
            local_objects = {"wm": self.wm}
            for k, v in execution.plugins.items():
                locals[k] = self.get_plugin_instance(v)

            r = code_exec(execution.call, globals={}, locals=local_objects)

            # Call cleanup for plugin modules that have implemented this method
            for _, x in local_objects.items():
                if hasattr(x, "cleanup") and callable(getattr(x, "cleanup")):
                    getattr(x, "cleanup")()

            return ExecutionResponseSchema(execution.id, "success", data=r)

        except Exception as exp:
            self.log.error(
                f"Execution {execution.id} failed.\n {exp.__class__.__name__}: {str(exp)}"
            )
            self.log.error(traceback.format_exc())
            return ExecutionResponseSchema(execution.id, "failure", errors=str(exp))
