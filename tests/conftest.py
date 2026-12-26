import subprocess
from typing import Any

import pytest


@pytest.fixture(autouse=True)
def _block_subprocess(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test may reach the real gws (and so a real Gmail account) by accident.

    Tests that need subprocess.run patch it themselves, which overrides this.
    """

    def blocked(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError(f"test tried to run a real subprocess: {args!r}")

    monkeypatch.setattr(subprocess, "run", blocked)
