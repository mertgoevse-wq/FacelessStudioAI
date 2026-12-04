"""Tests für Capability Registry und Budget Manager.
"""

from __future__ import annotations

import pytest
import sqlite3

from providers.registry import CapabilityRegistry
from providers.budget import BudgetManager


def test_capability_registry_persistence(tmp_path):
    db_path = tmp_path / "test_registry.db"
    conn = sqlite3.connect(str(db_path))
    registry = CapabilityRegistry(conn)

    registry.register_model(
        provider="nvidia",
        account="default",
        model_id="nvidia/nemotron-3",
        protocol="openai",
        is_local=False,
        capabilities={"text": "supported", "json": "supported"},
        context_capacity=8192,
    )

    models = registry.list_models()
    assert len(models) == 1
    assert models[0]["model_id"] == "nvidia/nemotron-3"
    assert models[0]["capabilities"]["json"] == "supported"
    conn.close()


def test_budget_manager_atomic_reservation(tmp_path):
    db_path = tmp_path / "test_budget.db"
    conn = sqlite3.connect(str(db_path))
    budget_mgr = BudgetManager(conn)

    budget_mgr.set_budget(scope="global", limit_usd=10.0)

    # Reserve budget
    reservation_id = budget_mgr.reserve("global", estimated_usd=2.0)
    assert reservation_id is not None

    # Check remaining
    status = budget_mgr.get_status("global")
    assert status["reserved_usd"] == 2.0
    assert status["limit_usd"] == 10.0

    # Commit usage
    budget_mgr.commit(reservation_id, actual_usd=1.5)
    status_after = budget_mgr.get_status("global")
    assert status_after["spent_usd"] == 1.5
    assert status_after["reserved_usd"] == 0.0
    conn.close()
