"""Materialize host adapter from registry profile."""
from __future__ import annotations

import json
from pathlib import Path

from orchestrator.hosts.detect import hosts_dir, load_registry
from orchestrator.hosts.links import ensure_dir_link, ensure_file_link


def dir_empty(path: Path) -> bool:
    if path.is_symlink() or not path.is_dir():
        return False
    try:
        next(path.iterdir())
    except StopIteration:
        return True
    except OSError:
        return False
    return False


def should_keep_empty_sandbox(entry: dict, rel: str, path: Path) -> bool:
    allowed = set(entry.get("sandbox_keep_empty") or [])
    return rel in allowed and dir_empty(path)


def _write_stub(path: Path, body: str) -> None:
    if path.is_file() and path.read_text(encoding="utf-8") == body:
        return
    path.write_text(body, encoding="utf-8")


def _ensure_rule_link(adapter_rules: Path, canonical: Path, filename: str) -> None:
    import shutil

    from orchestrator.hosts.links import link_or_junction

    if adapter_rules.is_symlink():
        adapter_rules.unlink()
    elif adapter_rules.is_file():
        adapter_rules.unlink()
    adapter_rules.mkdir(parents=True, exist_ok=True)
    dst = adapter_rules / filename
    if dst.is_symlink() or dst.exists():
        if dst.is_symlink() and dst.resolve() == canonical.resolve():
            return
        if dst.is_dir() and not dst.is_symlink():
            shutil.rmtree(dst)
        else:
            dst.unlink()
    link_or_junction(dst, canonical, directory=False)


def sync_hub_rules_adapter(
    adapter_rules: Path,
    root: Path,
    profile: dict,
) -> None:
    import shutil

    primary_rel = str(profile.get("rules_canonical") or "orchestrator/rules/hub-orchestrator.mdc")
    primary_name = str(profile.get("rules_adapter_name") or "hub-orchestrator.mdc")
    hub_rules = root / "orchestrator" / "rules"
    wanted: dict[str, Path] = {}
    primary = root / primary_rel
    if primary.is_file():
        wanted[primary_name] = primary.resolve()
    if hub_rules.is_dir():
        for f in hub_rules.iterdir():
            if not f.is_file():
                continue
            if f.name == "README.md":
                continue
            if f.suffix.lower() not in {".mdc", ".md"}:
                continue
            wanted[f.name] = f.resolve()
    if adapter_rules.is_symlink():
        adapter_rules.unlink()
    elif adapter_rules.is_file():
        adapter_rules.unlink()
    adapter_rules.mkdir(parents=True, exist_ok=True)
    for child in list(adapter_rules.iterdir()):
        if child.name in wanted:
            continue
        if child.is_symlink() or child.is_file():
            child.unlink()
        elif child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
    for name, canonical in wanted.items():
        _ensure_rule_link(adapter_rules, canonical, name)


def ensure_skill_adapter(adapter: Path, root: Path) -> None:
    import shutil

    if adapter.is_symlink() or adapter.is_file():
        adapter.unlink()
    adapter.mkdir(parents=True, exist_ok=True)
    wanted: dict[str, Path] = {}
    hub_skills = root / "orchestrator" / "skills"
    instance_skills = root / "setting" / "skills"
    if hub_skills.is_dir():
        for item in hub_skills.iterdir():
            if item.name.startswith("."):
                continue
            wanted[item.name] = item
    if instance_skills.is_dir():
        for item in instance_skills.iterdir():
            if item.name.startswith(".") or item.name == "README.md":
                continue
            if item.name in wanted:
                continue
            wanted[item.name] = item
    for child in list(adapter.iterdir()):
        if child.name not in wanted:
            if child.is_symlink() or child.is_file():
                child.unlink()
            elif child.is_dir():
                shutil.rmtree(child)
    for name, target in wanted.items():
        dst = adapter / name
        if target.is_dir():
            ensure_dir_link(dst, target)
        else:
            ensure_file_link(dst, target)


def _stub_body(registry: dict, entry: dict) -> str:
    ref = str(entry.get("stub_body_ref") or "")
    bodies = registry.get("stub_bodies") or {}
    return str(bodies.get(ref) or "@AGENTS.md\n")


def _write_hooks_json(hooks_json: Path, hooks_dir: Path, template_name: str) -> None:
    tpl_path = hosts_dir() / template_name
    raw = tpl_path.read_text(encoding="utf-8")
    hooks_rel = hooks_dir.as_posix()
    rendered = raw.replace("{hooks_dir}", hooks_rel)
    if hooks_json.is_file() and hooks_json.read_text(encoding="utf-8") == rendered:
        return
    hooks_json.write_text(rendered, encoding="utf-8")


def apply_profile(root: Path, entry: dict, registry: dict | None = None) -> None:
    reg = registry or load_registry()
    profile_name = str(entry.get("profile") or "index_only")
    profiles = reg.get("profiles") or {}
    profile = profiles.get(profile_name) if isinstance(profiles, dict) else {}
    if not isinstance(profile, dict):
        profile = {}

    adapter_dir_name = str(entry.get("adapter_dir") or "").strip()
    stubs = list(entry.get("stubs") or [])

    for stub_rel in stubs:
        _write_stub(root / stub_rel, _stub_body(reg, entry))

    if adapter_dir_name:
        adapter_dir = root / adapter_dir_name
        adapter_dir.mkdir(parents=True, exist_ok=True)

    if profile_name == "linked_full" and adapter_dir_name:
        adapter_dir = root / adapter_dir_name
        harness = root / str(profile.get("harness_relpath") or "orchestrator/scripts/harness")
        memory = root / str(profile.get("memory_relpath") or "orchestrator/memory")
        ensure_dir_link(adapter_dir / "memory", memory)
        ensure_dir_link(adapter_dir / "harness", harness)
        ensure_skill_adapter(adapter_dir / "skills", root)
        sync_hub_rules_adapter(adapter_dir / "rules", root, profile)
        hooks_dir = adapter_dir / "hooks"
        if hooks_dir.is_symlink():
            hooks_dir.unlink()
        hooks_dir.mkdir(parents=True, exist_ok=True)
        for script in profile.get("hook_scripts") or []:
            ensure_file_link(hooks_dir / script, harness / script)
        tpl = str(profile.get("hooks_template") or "hooks/linked_full.json")
        _write_hooks_json(adapter_dir / "hooks.json", hooks_dir, tpl)

    elif profile_name == "stub_skills" and adapter_dir_name:
        ensure_skill_adapter(root / adapter_dir_name / "skills", root)

    elif profile_name == "stub_rules" and adapter_dir_name:
        sync_hub_rules_adapter(root / adapter_dir_name / "rules", root, profile)

    elif profile_name == "stub_only" and adapter_dir_name:
        pass