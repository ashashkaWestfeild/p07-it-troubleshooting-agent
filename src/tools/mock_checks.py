"""Mock system checks. Owner: Tushar.

They read data/devices.json only. Nothing here touches the real machine.
Results are deterministic so tests and the demo are repeatable.
"""
import json
import time

from app import config
from app.models import CheckResult, CheckStatus

# How long a device marked "timeout" hangs: longer than the registry waits.
SIMULATED_HANG_S = config.TOOL_TIMEOUT_S + 1

DETAILS = {
    "ok": "No fault found.",
    "gateway_unreachable": "The laptop cannot reach the router (gateway).",
    "no_ip_address": "The laptop has not received an IP address.",
    "certificate_expired": "The VPN certificate has expired.",
    "service_stopped": "The VPN client service is not running.",
    "printer_offline": "The printer is offline.",
    "queue_stuck": "The print queue is stuck.",
    "paper_jam": "The printer reports a paper jam.",
    "memory_pressure": "Memory is almost full.",
    "disk_full": "The disk is almost full.",
}


def _load_devices() -> dict:
    return json.loads((config.DATA_DIR / "devices.json").read_text(encoding="utf-8"))


def _check(tool: str, field: str, target_id: str) -> CheckResult:
    device = _load_devices().get(target_id)
    if not isinstance(device, dict) or field not in device:
        return CheckResult(tool=tool, target_id=target_id, status=CheckStatus.NOT_FOUND,
                           detail=f"No device {target_id} is registered.")
    finding = device[field]
    if finding == "timeout":
        time.sleep(SIMULATED_HANG_S)
        return CheckResult(tool=tool, target_id=target_id, status=CheckStatus.TIMEOUT,
                           detail="The device did not answer.")
    status = CheckStatus.OK if finding == "ok" else CheckStatus.FAULT
    return CheckResult(tool=tool, target_id=target_id, status=status, finding=finding,
                       detail=DETAILS.get(finding, finding))


def check_network(target_id: str) -> CheckResult:
    return _check("check_network", "network", target_id)


def check_vpn(target_id: str) -> CheckResult:
    return _check("check_vpn", "vpn", target_id)


def check_printer(target_id: str) -> CheckResult:
    return _check("check_printer", "printer", target_id)


def check_performance(target_id: str) -> CheckResult:
    return _check("check_performance", "performance", target_id)
