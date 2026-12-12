"""Test helpers.

``async def`` tests run on a fresh event loop through a small hook, so the test suite needs only
pytest (no pytest-asyncio).
"""

from __future__ import annotations

import asyncio
import inspect
from pathlib import Path

import pytest

CONFORMANCE = Path(__file__).resolve().parents[2] / "head" / "conformance"


@pytest.hookimpl(tryfirst=True)
def pytest_pyfunc_call(pyfuncitem: pytest.Function) -> bool | None:
    if inspect.iscoroutinefunction(pyfuncitem.obj):
        names = pyfuncitem._fixtureinfo.argnames
        kwargs = {name: pyfuncitem.funcargs[name] for name in names}
        asyncio.run(pyfuncitem.obj(**kwargs))
        return True
    return None
