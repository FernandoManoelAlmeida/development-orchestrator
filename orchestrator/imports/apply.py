"""Copy discovered toolkit items into the hub orchestrator tree."""
from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from orchestrator.imports.discover import PROTECTED_RULE_NAMES, ImportItem


@dataclass
class ApplyResult:
    copied: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    merged: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _copy_tree_merge(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.rglob("*"):
        if item.is_dir():
            continue
        rel = item.relative_to(src)
        target = dst / rel
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)


def _copy_tree_force(src: Path, dst: Path) -> None:
    if dst.exists():
        if dst.is_symlink() or dst.is_file():
            dst.unlink()
        elif dst.is_dir():
            shutil.rmtree(dst)
    shutil.copytree(src, dst)


def apply_item(item: ImportItem, mode: str) -> str:
    """Return action taken: copied, skipped, merged, protected."""
    dst = item.dst
    if item.kind == "rule" and dst.name in PROTECTED_RULE_NAMES:
        return "protected"

    exists = dst.exists()
    if exists and mode == "skip":
        return "skipped"

    if item.kind == "skill":
        if not item.src.is_dir():
            return "skipped"
        if not exists:
            shutil.copytree(item.src, dst)
            return "copied"
        if mode == "force":
            _copy_tree_force(item.src, dst)
            return "copied"
        if mode == "merge":
            _copy_tree_merge(item.src, dst)
            return "merged"
        return "skipped"

    if not item.src.is_file():
        return "skipped"
    if not exists:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item.src, dst)
        return "copied"
    if mode == "force":
        shutil.copy2(item.src, dst)
        return "copied"
    if mode == "merge":
        return "skipped"
    return "skipped"


def apply_items(items: list[ImportItem], mode: str) -> ApplyResult:
    result = ApplyResult()
    for item in items:
        action = apply_item(item, mode)
        rel = item.dst.as_posix()
        if action == "copied":
            result.copied.append(rel)
        elif action == "skipped":
            result.skipped.append(rel)
        elif action == "merged":
            result.merged.append(rel)
        elif action == "protected":
            result.warnings.append(f"protected rule not imported: {item.src.name}")
    return result


def load_imports_manifest(hub_root: Path) -> dict:
    path = hub_root / "setting" / "imports.json"
    if not path.is_file():
        return {"schemaVersion": 1, "sources": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"schemaVersion": 1, "sources": []}
    if not isinstance(data, dict):
        return {"schemaVersion": 1, "sources": []}
    if not isinstance(data.get("sources"), list):
        data["sources"] = []
    return data


def update_imports_manifest(
    hub_root: Path,
    *,
    source_type: str,
    source_label: str,
    items: list[ImportItem],
    applied: ApplyResult,
) -> None:
    data = load_imports_manifest(hub_root)
    inventory: dict[str, list[str]] = {"skills": [], "rules": [], "agents": []}
    for rel in applied.copied + applied.merged:
        if "/skills/" in rel:
            slug = rel.split("/skills/")[-1].split("/")[0]
            inventory["skills"].append(slug)
        elif "/rules/" in rel:
            inventory["rules"].append(Path(rel).name)
        elif "/agents/" in rel:
            inventory["agents"].append(rel.split("/agents/")[-1])
    entry = {
        "type": source_type,
        "importedAt": date.today().isoformat(),
        "items": inventory,
    }
    if source_type == "path":
        entry["path"] = source_label
    else:
        entry["url"] = source_label
    data.setdefault("sources", []).append(entry)
    path = hub_root / "setting" / "imports.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")