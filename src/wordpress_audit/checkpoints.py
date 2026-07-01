from __future__ import annotations

from pathlib import Path
from typing import Any

from .io_utils import read_json, write_json


def checkpoint_path(output_dir: Path, name: str) -> Path:
    return output_dir / "state" / f"{name}_checkpoint.json"


def load_checkpoint(output_dir: Path, name: str) -> dict[str, Any]:
    return read_json(checkpoint_path(output_dir, name), default={}) or {}


def save_checkpoint(output_dir: Path, name: str, data: dict[str, Any]) -> None:
    write_json(checkpoint_path(output_dir, name), data)
