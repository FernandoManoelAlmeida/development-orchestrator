"""Symlink/junction helpers for host adapters."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


def windows_host() -> bool:
    return os.name == "nt"


def link_or_junction(link: Path, target: Path, *, directory: bool) -> None:
    rel = os.path.relpath(target, link.parent)
    try:
        link.symlink_to(rel, target_is_directory=directory)
        return
    except OSError:
        if not windows_host():
            raise
    if directory:
        completed = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            check=False,
            capture_output=True,
            text=True,
        )
        if completed.returncode == 0 and (link.exists() or link.is_symlink()):
            return
        raise OSError(completed.stderr or completed.stdout or "junction failed")
    shutil.copy2(target, link)


def ensure_dir_link(link: Path, target: Path) -> None:
    if link.is_symlink() and link.resolve() == target.resolve():
        return
    if link.exists() and not link.is_symlink() and link.is_dir() and link.resolve() == target.resolve():
        return
    if link.is_symlink() or link.is_file():
        link.unlink()
    elif link.is_dir():
        shutil.rmtree(link)
    link_or_junction(link, target, directory=True)


def ensure_file_link(link: Path, target: Path) -> None:
    if link.is_symlink() and link.resolve() == target.resolve():
        return
    if (
        windows_host()
        and link.is_file()
        and not link.is_symlink()
        and link.read_bytes() == target.read_bytes()
    ):
        return
    if link.is_symlink() or link.is_file():
        link.unlink()
    elif link.is_dir():
        shutil.rmtree(link)
    link.parent.mkdir(parents=True, exist_ok=True)
    link_or_junction(link, target, directory=False)