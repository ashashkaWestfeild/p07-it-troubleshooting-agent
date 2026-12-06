"""Allowlist and dispatcher for tool calls. Owner: Tushar."""
import logging
import threading

from pydantic import ValidationError

from app import config
from app.models import CheckRequest, CheckResult, CheckStatus
from tools import mock_checks
from tools.schemas import TOOLS

log = logging.getLogger(__name__)

FUNCTIONS = {
    "check_network": mock_checks.check_network,
    "check_vpn": mock_checks.check_vpn,
    "check_printer": mock_checks.check_printer,
    "check_performance": mock_checks.check_performance,
}


class ToolRegistry:
    def __init__(self, timeout_s: float = config.TOOL_TIMEOUT_S):
        self.timeout_s = timeout_s

    def run(self, request: CheckRequest) -> CheckResult:
        """Validate and run one check. Never raises.

        Unknown tool or malformed ID -> INVALID, without calling any function.
        Unknown device -> NOT_FOUND. Slow check -> TIMEOUT.
        """
        if request.tool not in TOOLS:
            return self._failure(request, CheckStatus.INVALID, "That check is not allowed.")
        schema, _ = TOOLS[request.tool]
        try:
            arguments = schema(target_id=request.target_id)
        except ValidationError:
            return self._failure(request, CheckStatus.INVALID, "The ID format is not valid.")

        # A daemon thread: if the check hangs, we stop waiting and the program can
        # still close at once. (A thread pool's workers are waited for at exit.)
        outcome: dict = {}
        worker = threading.Thread(target=self._call, daemon=True,
                                  args=(FUNCTIONS[request.tool], arguments.target_id, outcome))
        worker.start()
        worker.join(self.timeout_s)
        if worker.is_alive():
            return self._failure(request, CheckStatus.TIMEOUT, "The check timed out.")
        if "error" in outcome:  # a broken check must not end the conversation
            log.error("check %s failed", request.tool, exc_info=outcome["error"])
            return self._failure(request, CheckStatus.INVALID, "The check failed to run.")
        return outcome["result"]

    @staticmethod
    def _call(function, target_id: str, outcome: dict) -> None:
        """Run one check in the worker thread and keep its result or error."""
        try:
            outcome["result"] = function(target_id)
        except Exception as error:
            outcome["error"] = error

    @staticmethod
    def _failure(request: CheckRequest, status: CheckStatus, detail: str) -> CheckResult:
        return CheckResult(tool=request.tool, target_id=request.target_id,
                           status=status, detail=detail)
