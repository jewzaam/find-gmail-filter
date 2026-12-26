import logging
import subprocess
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from find_gmail_filter import __main__ as cli

MESSAGE_ID = "abc123@mail.example.com"


def test_missing_gws_binary_is_a_gws_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(*args: Any, **kwargs: Any) -> Any:
        raise FileNotFoundError(2, "No such file or directory", "gws")

    monkeypatch.setattr(subprocess, "run", missing)
    with pytest.raises(cli.GwsError, match="cannot run gws"):
        cli.run_gws(["gmail"], {})
    assert cli.main([MESSAGE_ID]) == cli.EXIT_ERROR


def test_a_failing_filter_check_names_the_filter() -> None:
    filters = {"filter": [{"id": "f9", "criteria": {"from": "a@example.com"}}]}

    def run(resource_args: list[str], params: dict[str, Any]) -> dict[str, Any]:
        if resource_args[-2:] == ["filters", "list"]:
            return filters
        if params["q"] == f"rfc822msgid:{MESSAGE_ID}":
            return {"messages": [{"id": "1"}]}
        raise cli.GwsError("messages list failed (exit 1): auth expired")

    with patch.object(cli, "run_gws", side_effect=run):
        with pytest.raises(cli.GwsError, match=r"filter f9 \(from:\(a@example.com\)\)"):
            cli.find_matching_filters(MESSAGE_ID, jobs=1)


def test_unwritable_log_file_exits_with_an_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # pytest's own handler makes basicConfig a no-op; start from a bare root logger.
    monkeypatch.setattr(logging.root, "handlers", [])
    assert cli.main([MESSAGE_ID, "--log-file", str(tmp_path)]) == cli.EXIT_ERROR
    assert "cannot open log file" in capsys.readouterr().err
