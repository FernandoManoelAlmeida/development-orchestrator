#!/usr/bin/env python3
"""Harness smoke: stubs, child AGENTS, proxies, and hooks. Exit 0 = OK."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

from _setting_io import hub_root_from_file, load_json as _load_json_file, manifest_repo_entries

def _foreign_paths_from_registry(root: Path, active_ide: str) -> list[str]:
    path = root / "orchestrator" / "hosts" / "registry.json"
    if not path.is_file():
        path = hub_root() / "orchestrator" / "hosts" / "registry.json"
    if not path.is_file():
        return []
    reg = load_json(path)
    hub = path.resolve().parents[2]
    if str(hub) not in sys.path:
        sys.path.insert(0, str(hub))
    try:
        from orchestrator.hosts.detect import foreign_adapter_paths
    except ImportError:
        return []
    return foreign_adapter_paths(reg, active_ide)

CANONICAL_LINK_RE = re.compile(
    r"\[`?(repos/[^\]`\s]+|/home/[^\]`\s]+|\.cursor/[^\]`\s]+)`?\]\(([^)]+)\)"
    r"|\[([^\]]+)\]\((repos/[^)]+)\)"
    r"|repos/[A-Za-z0-9_ .%-]+(?:/[A-Za-z0-9_ .%-]+)*\.md",
)
SKILL_PATH_RE = re.compile(
    r"(?:\[`)?(repos/[^\]`\n]+?/SKILL\.md)(?:`\])?(?:\([^)]*\))?"
)


def hub_root() -> Path:
    try:
        return hub_root_from_file(Path(__file__))
    except ValueError:
        return Path(__file__).resolve().parents[3]


def load_json(path: Path) -> dict:
    return _load_json_file(path)


def load_fixture(root: Path) -> dict:
    return load_json(root / "orchestrator" / "scripts" / "harness" / "routing.fixture.json")


def load_instance_routing(root: Path) -> dict:
    path = root / "setting" / "routing.json"
    if not path.is_file():
        return {}
    return load_json(path)


def merge_routing(fixture: dict, instance: dict) -> dict:
    out = dict(fixture)
    out["children"] = list(fixture.get("children") or []) + list(instance.get("children") or [])
    out["proxy_groups"] = list(fixture.get("proxy_groups") or []) + list(
        instance.get("proxy_groups") or []
    )
    presence = list(fixture.get("hub_presence") or [])
    if instance:
        for rel in (
            "setting/ROUTING.md",
            "setting/GUARDRAILS.md",
            "setting/MEMORY.md",
            "setting/LANGUAGE.md",
            "setting/language.json",
            "setting/INIT.md",
            "setting/init.json",
            "setting/TUTORIAL.md",
            "setting/routing.json",
            "setting/skills/README.md",
        ):
            if rel not in presence:
                presence.append(rel)
    out["hub_presence"] = presence
    return out


def load_manifest_ids(root: Path) -> set[str]:
    path = root / "setting/repos.manifest.json"
    data = load_json(path)
    return {
        str(r.get("id") or "").strip()
        for r in manifest_repo_entries(data)
        if str(r.get("id") or "").strip()
    }


def _adapter_points_to(path: Path, target: Path) -> bool:
    try:
        if path.resolve() == target.resolve():
            return True
    except OSError:
        return False
    if os.name == "nt" and path.is_file() and target.is_file() and not path.is_symlink():
        try:
            return path.read_bytes() == target.read_bytes()
        except OSError:
            return False
    return False


def check_exists(root: Path, rel: str, errors: list[str], label: str) -> None:
    p = root / rel
    if not p.exists():
        errors.append(f"{label}: missing — {rel}")


def load_host(root: Path, fixture: dict) -> dict:
    rel = fixture.get("host_file", "setting/host.json")
    path = root / rel
    if not path.is_file():
        return {}
    return load_json(path)


def check_stubs(root: Path, fixture: dict, errors: list[str], host: dict) -> None:
    target = fixture["stub_target"]
    stubs = list(host.get("stubs") or fixture.get("stubs") or [])
    for stub in stubs:
        path = root / stub
        if not path.is_file():
            errors.append(f"stub: missing — {stub}")
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if target not in text and "@AGENTS.md" not in text:
            errors.append(f"stub: {stub} does not point to {target}")


def check_host_adapter(root: Path, host: dict, errors: list[str], warnings: list[str]) -> None:
    if not host:
        warnings.append("setting/host.json missing — run bootstrap to detect IDE/AI")
        return
    ide = host.get("ide") or "unknown"
    for rel in host.get("adapter") or []:
        if not (root / rel).exists():
            errors.append(f"adapter {ide}: missing — {rel}")
    unused = _foreign_paths_from_registry(root, ide)
    for rel in unused:
        path = root / rel
        if not path.exists() and not path.is_symlink():
            continue
        if _foreign_adapter_empty(path):
            warnings.append(f"empty adapter folder of another host: {rel}")
            continue
        errors.append(f"adapter of another host still present: {rel}")
    check_adapter_skill_refs(root, host, errors)
    check_adapter_rule_ref(root, host, errors)
    check_extra_hub_rules(root, host, warnings)


def _foreign_adapter_empty(path: Path) -> bool:
    if path.is_symlink() or path.is_file():
        return False
    if not path.is_dir():
        return False
    try:
        next(path.iterdir())
    except StopIteration:
        return True
    return False


def _skill_sources(root: Path) -> list[Path]:
    sources = [root / "orchestrator" / "skills"]
    instance = root / "setting" / "skills"
    if instance.is_dir():
        sources.append(instance)
    return sources


def check_adapter_skill_refs(root: Path, host: dict, errors: list[str]) -> None:
    rel = host.get("skill_refs") or ""
    if not rel:
        return
    adapter = root / rel
    if not adapter.exists() and not adapter.is_symlink():
        errors.append(f"adapter skills: missing — {rel}")
        return
    if adapter.is_symlink():
        errors.append(
            f"adapter skills: {rel} must be a folder of links, not a folder symlink"
        )
        return
    if not adapter.is_dir():
        errors.append(f"adapter skills: {rel} is not a folder")
        return

    expected: dict[str, Path] = {}
    for src in _skill_sources(root):
        for item in src.iterdir():
            if item.name.startswith("."):
                continue
            if item.name == "README.md" and src.name == "skills" and src.parent.name == "setting":
                continue
            if item.name in expected and expected[item.name].resolve() != item.resolve():
                errors.append(f"adapter skills: duplicate name {item.name}")
                continue
            expected[item.name] = item

    for name, target in expected.items():
        link = adapter / name
        if not link.is_symlink() and not (os.name == "nt" and link.exists()):
            errors.append(f"adapter skills: {rel}/{name} must be a link")
            continue
        if not _adapter_points_to(link, target):
            errors.append(f"adapter skills: {rel}/{name} does not point to {target}")

    sample = adapter / "generic" / "caveman" / "SKILL.md"
    canonical = (root / "orchestrator" / "skills" / "generic" / "caveman" / "SKILL.md").resolve()
    if not sample.is_file():
        errors.append(f"adapter skills: AI does not find {rel}/generic/caveman/SKILL.md")
    elif sample.resolve() != canonical:
        errors.append(f"adapter skills: {rel}/generic/caveman/SKILL.md does not resolve to the canonical file")

    instance_skills = root / "setting" / "skills"
    if instance_skills.is_dir():
        sample_group = None
        for item in sorted(instance_skills.iterdir()):
            if item.is_dir() and not item.name.startswith("."):
                sample_group = item
                break
        if sample_group is not None:
            skills = sorted(sample_group.glob("*/SKILL.md"))
            if skills:
                rel_skill = skills[0].relative_to(instance_skills)
                found = adapter / rel_skill
                if not found.is_file():
                    errors.append(
                        f"adapter skills: AI does not find {rel}/{rel_skill.as_posix()}"
                    )
                elif found.resolve() != skills[0].resolve():
                    errors.append(
                        f"adapter skills: {rel}/{rel_skill.as_posix()} does not resolve to setting/skills"
                    )


def check_adapter_rule_ref(root: Path, host: dict, errors: list[str]) -> None:
    rel = host.get("rule_refs") or ""
    if not rel:
        return
    path = root / rel
    canonical = (root / "orchestrator" / "rules" / "hub-orchestrator.mdc").resolve()
    if not path.exists() and not path.is_symlink():
        errors.append(f"adapter rules: missing — {rel}")
        return
    if not path.is_symlink() and not (os.name == "nt" and path.is_file()):
        errors.append(f"adapter rules: {rel} must be a link to orchestrator/rules/hub-orchestrator.mdc")
        return
    if not _adapter_points_to(path, canonical):
        errors.append(f"adapter rules: {rel} does not point to orchestrator/rules/hub-orchestrator.mdc")


def check_extra_hub_rules(root: Path, host: dict, warnings: list[str]) -> None:
    rel = host.get("rule_refs") or ""
    if not rel:
        return
    rule_path = root / rel
    adapter_rules_dir = rule_path.parent
    hub_rules = root / "orchestrator" / "rules"
    if not hub_rules.is_dir() or not adapter_rules_dir.is_dir():
        return
    for f in hub_rules.iterdir():
        if not f.is_file() or f.name == "README.md":
            continue
        if f.suffix.lower() not in {".mdc", ".md"}:
            continue
        link = adapter_rules_dir / f.name
        if not link.exists():
            warnings.append(f"adapter rules: no link for orchestrator/rules/{f.name}")
        elif not _adapter_points_to(link, f.resolve()):
            warnings.append(
                f"adapter rules: link for orchestrator/rules/{f.name} does not resolve to canonical"
            )


def check_children(
    root: Path,
    fixture: dict,
    manifest_ids: set[str],
    errors: list[str],
    warnings: list[str],
) -> None:
    ci = os.environ.get("GITHUB_ACTIONS") == "true"
    for child in fixture.get("children") or []:
        rel = child["agents"]
        if ci and not (root / rel).exists():
            warnings.append(f"child {child['id']}: missing clone — {rel}")
        else:
            check_exists(root, rel, errors, f"child {child['id']}")
        if child.get("in_manifest"):
            if child["id"] not in manifest_ids:
                errors.append(f"manifest: missing id — {child['id']}")


def extract_canonical_skill_paths(proxy_text: str) -> list[str]:
    found = SKILL_PATH_RE.findall(proxy_text)
    bare = re.findall(r"(?<![`[(])repos/[^\s\)\"']+/SKILL\.md", proxy_text)
    out: list[str] = []
    for p in found + bare:
        p = p.strip().rstrip(")")
        if p not in out:
            out.append(p)
    return out


def check_proxies(root: Path, fixture: dict, errors: list[str], warnings: list[str]) -> None:
    for group in fixture.get("proxy_groups") or []:
        gdir = root / group["dir"]
        if not gdir.is_dir():
            errors.append(f"proxy group: missing folder — {group['dir']}")
            continue
        skill_files = sorted(gdir.glob("*/SKILL.md"))
        if not skill_files:
            errors.append(f"proxy group: no SKILL.md — {group['dir']}")
            continue
        hint = group.get("canonical_hint", "")
        for skill in skill_files:
            text = skill.read_text(encoding="utf-8", errors="replace")
            paths = extract_canonical_skill_paths(text)
            if not paths:
                if "repos/" not in text:
                    warnings.append(
                        f"proxy without canonical path repos/.../SKILL.md: {skill.relative_to(root)}"
                    )
                continue
            for rel in paths:
                candidate = root / rel.replace("%20", " ")
                if not candidate.is_file():
                    repo_part = Path(rel.replace("%20", " ")).parts
                    if len(repo_part) >= 2:
                        repo_dir = root / repo_part[0] / repo_part[1]
                        if not repo_dir.exists():
                            warnings.append(
                                f"proxy: clone missing ({repo_dir.relative_to(root)}); "
                                f"canonical {rel} — {skill.relative_to(root)}"
                            )
                            continue
                    errors.append(
                        f"broken proxy: {skill.relative_to(root)} → {rel}"
                    )
            if hint and hint not in text and hint.replace(" ", "%20") not in text:
                warnings.append(
                    f"proxy without hint {hint}: {skill.relative_to(root)}"
                )


def check_hub_skills_and_hooks(root: Path, fixture: dict, errors: list[str], host: dict | None = None) -> None:
    for rel in fixture.get("hub_skills", []):
        check_exists(root, rel, errors, "hub skill")
    for rel in fixture.get("hub_presence", []):
        check_exists(root, rel, errors, "hub presence")
    host = load_host(root, fixture)
    hooks = list(host.get("hooks") or fixture.get("hooks") or [])
    harness = (root / "orchestrator" / "scripts" / "harness").resolve()
    for rel in hooks:
        check_exists(root, rel, errors, "hook")
        path = root / rel
        if rel.endswith(".py"):
            expected = harness / Path(rel).name
            if not path.is_symlink() and not (os.name == "nt" and path.is_file()):
                errors.append(f"hook: {rel} must be a link to orchestrator/scripts/harness/{Path(rel).name}")
            elif not _adapter_points_to(path, expected):
                errors.append(f"hook: {rel} does not point to orchestrator/scripts/harness/{Path(rel).name}")
    return host


def check_language(root: Path, errors: list[str], warnings: list[str]) -> None:
    path = root / "setting" / "language.json"
    if not path.is_file():
        errors.append("language: setting/language.json missing")
        return
    try:
        data = load_json(path)
    except (OSError, json.JSONDecodeError):
        errors.append("language: setting/language.json invalid")
        return
    for key in ("chat", "template"):
        value = str(data.get(key) or "").strip()
        if not value:
            errors.append(f"language: {key} missing; template default is en-US")
    repos_map = data.get("repos")
    if repos_map is None:
        repos_map = {}
    if not isinstance(repos_map, dict):
        errors.append("language: repos must be a map of repo id to language")
        repos_map = {}
    if not data.get("asked"):
        warnings.append(
            "language: asked=false — start languages wait until the template is started; default en-US"
        )
    manifest = root / "setting" / "repos.manifest.json"
    if manifest.is_file():
        for item in manifest_repo_entries(load_json(manifest)):
            rid = str(item.get("id") or "").strip()
            rel = str(item.get("path") or f"repos/{rid}").strip()
            if not rid:
                continue
            clone = root / rel
            if clone.is_dir() and (clone / ".git").exists():
                lang = str(repos_map.get(rid) or "").strip()
                if not lang:
                    warnings.append(
                        f"language: repo {rid} installed without language; ask that repo; default en-US"
                    )


def check_init(root: Path, errors: list[str], warnings: list[str]) -> None:
    path = root / "setting" / "init.json"
    if not path.is_file():
        errors.append("init: setting/init.json missing")
        return
    try:
        data = load_json(path)
    except (OSError, json.JSONDecodeError):
        errors.append("init: setting/init.json invalid")
        return
    tutorial = str(data.get("tutorial") or "").strip()
    if tutorial not in {"pending", "on", "skipped", "done"}:
        errors.append("init: tutorial must be pending, on, skipped, or done")
    if not data.get("started"):
        warnings.append(
            "init: started=false — tell the user how to start the template; offer tutorial or skip"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Hub harness routing smoke")
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Hub root (default: detected from this file)",
    )
    parser.add_argument(
        "--overlay",
        type=Path,
        action="append",
        default=[],
        metavar="FIXTURE.json",
        help="Merge additional routing fixture JSON (repeatable)",
    )
    args = parser.parse_args()
    root = (args.root or hub_root()).resolve()

    errors: list[str] = []
    warnings: list[str] = []

    if not (root / "AGENTS.md").is_file():
        print(f"FAIL: AGENTS.md missing in {root}", file=sys.stderr)
        return 1

    fixture = merge_routing(load_fixture(root), load_instance_routing(root))
    for overlay_path in args.overlay:
        if overlay_path.is_file():
            fixture = merge_routing(fixture, load_json(overlay_path))
        else:
            print(f"FAIL: overlay missing — {overlay_path}", file=sys.stderr)
            return 1
    manifest_ids = load_manifest_ids(root)

    host = load_host(root, fixture)
    check_stubs(root, fixture, errors, host)
    check_host_adapter(root, host, errors, warnings)
    check_children(root, fixture, manifest_ids, errors, warnings)
    check_proxies(root, fixture, errors, warnings)
    check_hub_skills_and_hooks(root, fixture, errors, host)
    check_language(root, errors, warnings)
    check_init(root, errors, warnings)

    for w in warnings:
        print(f"WARN: {w}")
    if errors:
        for e in errors:
            print(f"FAIL: {e}", file=sys.stderr)
        print(f"harness_smoke: {len(errors)} error(s), {len(warnings)} warning(s)", file=sys.stderr)
        return 1

    print(f"harness_smoke: OK ({len(warnings)} warning(s)) — root={root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
