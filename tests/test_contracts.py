"""Checks on the shared contracts and data. These must always pass."""
import json

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import config
from interface.api import app
from app.models import Category, Extraction
from app.playbook import load_playbook


def devices():
    raw = json.loads((config.DATA_DIR / "devices.json").read_text(encoding="utf-8"))
    return {key: value for key, value in raw.items() if not key.startswith("_")}


def test_playbook_covers_every_category():
    assert set(load_playbook()) == set(Category)


def test_fix_ids_are_unique():
    ids = [fix.id for entry in load_playbook().values() for fix in entry.fixes]
    assert len(ids) == len(set(ids))


def test_every_device_fault_has_a_fix():
    field = {Category.WIFI: "network", Category.VPN: "vpn",
             Category.PRINTER: "printer", Category.PERFORMANCE: "performance"}
    for category, entry in load_playbook().items():
        covered = {finding for fix in entry.fixes for finding in fix.findings}
        found = {d[field[category]] for d in devices().values() if field[category] in d}
        assert found - {"ok", "timeout"} <= covered, category


def test_extraction_rejects_unexpected_fields():
    with pytest.raises(ValidationError):
        Extraction.model_validate({"intent": "other", "command": "format c:"})


def test_api_health():
    assert TestClient(app).get("/health").json() == {"status": "ok"}
