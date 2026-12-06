"""Argument schemas for the mock system checks. Owner: Tushar."""
from pydantic import BaseModel, ConfigDict, Field


class DeviceArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    target_id: str = Field(pattern=r"^LAP-[0-9]{3}$", description="Laptop ID, e.g. LAP-101")


class PrinterArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    target_id: str = Field(pattern=r"^PRN-[0-9]{2}$", description="Printer ID, e.g. PRN-01")


TOOLS: dict[str, tuple[type[BaseModel], str]] = {
    "check_network": (DeviceArgs, "Check a laptop's network connection."),
    "check_vpn": (DeviceArgs, "Check a laptop's VPN client and certificate."),
    "check_printer": (PrinterArgs, "Check a printer's state and queue."),
    "check_performance": (DeviceArgs, "Check a laptop's memory and disk pressure."),
}


def describe_tools() -> list[dict]:
    """Return the tools in function-calling (JSON Schema) format."""
    return [
        {"type": "function",
         "function": {"name": name, "description": description,
                      "parameters": model.model_json_schema()}}
        for name, (model, description) in TOOLS.items()
    ]
