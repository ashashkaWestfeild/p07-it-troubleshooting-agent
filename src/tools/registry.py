"""Allowlist and dispatcher for tool calls. Owner: Tushar."""
import logging
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout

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

        pool = ThreadPoolExecutor(max_workers=1)
        try:
            future = pool.submit(FUNCTIONS[request.tool], arguments.target_id)
            return future.result(timeout=self.timeout_s)
        except FutureTimeout:
            return self._failure(request, CheckStatus.TIMEOUT, "The check timed out.")
        except Exception:  # a broken check must not end the conversation
            log.exception("check %s failed", request.tool)
            return self._failure(request, CheckStatus.INVALID, "The check failed to run.")
        finally:
            pool.shutdown(wait=False)

    @staticmethod
    def _failure(request: CheckRequest, status: CheckStatus, detail: str) -> CheckResult:
        return CheckResult(tool=request.tool, target_id=request.target_id,
                           status=status, detail=detail)
