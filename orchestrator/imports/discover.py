"""Discover skills, rules, and agents in a local or cloned toolkit pack."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

MANIFEST_NAMES = ("toolkit.manifest.json", ".orchestrator-toolkit.json")
PROTECTED_RULE_NAMES = frozenset({"hub-orchestrator.mdc"})
SKIP_DIR_NAMES = frozenset(
    {
        ".git",
        "node_modules",
        "venv",
        ".venv",
        "__pycache__",
        "dist",
        "build",
        ".orchestrator",
    }
)
SECRET_PATTERNS = (
    re.compile(r"(^|/)\.env(\.|$)"),
    re.compile(r"credentials", re.I),
    re.compile(r"\.pem$", re.I),
)
DEFAULT_MAX_FILES = 500
DEFAULT_MAX_BYTES = 50 * 1024 * 1024


@dataclass(frozen=True)
class ImportItem:
    kind: str
    slug: str
    src: Path
    dst: Path
    origin: str

    def dst_rel(self, hub_root: Path) -> str:
        return self.dst.relative_to(hub_root).as_posix()


def _is_secret_path(rel: str) -> bool:
    return any(p.search(rel) for p in SECRET_PATTERNS)


def _skip_dir(name: str) -> bool:
    return name.startswith(".") and name not in {".cursor", ".claude"} or name in SKIP_DIR_NAMES


def _depth(pack_root: Path, path: Path) -> int:
    try:
        return len(path.relative_to(pack_root).parts)
    except ValueError:
        return 999


def _rule_slug(path: Path) -> str:
    return path.name


def _skill_slug(skill_md: Path) -> str:
    return skill_md.parent.name


def _agent_slug(pack_root: Path, path: Path) -> str:
    rel = path.relative_to(pack_root).as_posix()
    return rel.replace("/", "-")


def _hub_dst(hub_root: Path, kind: str, slug: str, src: Path, pack_root: Path) -> Path:
    if kind == "skill":
        return hub_root / "orchestrator" / "skills" / slug
    if kind == "rule":
        return hub_root / "orchestrator" / "rules" / src.name
    if kind == "agent":
        try:
            rel = src.relative_to(pack_root)
        except ValueError:
            rel = Path(src.name)
        return hub_root / "orchestrator" / "agents" / rel
    raise ValueError(f"unknown kind: {kind}")


def _add_item(
    items: dict[tuple[str, str], ImportItem],
    hub_root: Path,
    pack_root: Path,
    kind: str,
    slug: str,
    src: Path,
    origin: str,
    *,
    file_cap: int,
    bytes_cap: int,
    counters: list[int],
) -> None:
    if not src.exists():
        return
    if kind == "rule" and src.name in PROTECTED_RULE_NAMES:
        return
    rel = src.relative_to(pack_root).as_posix() if src.is_relative_to(pack_root) else src.name
    if _is_secret_path(rel):
        return
    if src.is_file():
        counters[0] += 1
        counters[1] += src.stat().st_size
    elif src.is_dir():
        for f in src.rglob("*"):
            if f.is_file() and not any(_skip_dir(p) for p in f.relative_to(src).parts):
                counters[0] += 1
                counters[1] += f.stat().st_size
    if counters[0] > file_cap or counters[1] > bytes_cap:
        return
    dst = _hub_dst(hub_root, kind, slug, src, pack_root)
    key = (kind, slug if kind != "rule" else _rule_slug(src))
    if key in items:
        return
    items[key] = ImportItem(kind=kind, slug=slug, src=src.resolve(), dst=dst, origin=origin)


def _load_manifest(pack_root: Path) -> dict | None:
    for name in MANIFEST_NAMES:
        path = pack_root / name
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            return data if isinstance(data, dict) else None
    return None


def _discover_manifest(
    pack_root: Path,
    hub_root: Path,
    items: dict[tuple[str, str], ImportItem],
    counters: list[int],
    file_cap: int,
    bytes_cap: int,
) -> None:
    data = _load_manifest(pack_root)
    if not data:
        return
    for raw in data.get("items") or []:
        if not isinstance(raw, dict):
            continue
        kind = str(raw.get("kind") or "").strip().lower()
        rel_from = str(raw.get("from") or "").strip()
        if kind not in {"skill", "rule", "agent"} or not rel_from:
            continue
        src = (pack_root / rel_from).resolve()
        if not src.exists():
            continue
        slug = str(raw.get("slug") or "").strip()
        if not slug:
            if kind == "skill":
                slug = src.name if src.is_dir() else _skill_slug(src) if src.name == "SKILL.md" else src.stem
            elif kind == "rule":
                slug = _rule_slug(src)
            else:
                slug = _agent_slug(pack_root, src)
        _add_item(
            items,
            hub_root,
            pack_root,
            kind,
            slug,
            src,
            "manifest",
            file_cap=file_cap,
            bytes_cap=bytes_cap,
            counters=counters,
        )


def _iter_skill_md(roots: list[Path], pack_root: Path, max_depth: int) -> list[Path]:
    found: list[Path] = []
    for root in roots:
        if not root.is_dir():
            continue
        for skill_md in root.rglob("SKILL.md"):
            if any(_skip_dir(p) for p in skill_md.relative_to(pack_root).parts):
                continue
            if _depth(pack_root, skill_md) > max_depth:
                continue
            found.append(skill_md)
    return found


def _scan_hub_orchestrator(
    pack_root: Path,
    hub_root: Path,
    items: dict[tuple[str, str], ImportItem],
    counters: list[int],
    file_cap: int,
    bytes_cap: int,
) -> None:
    base = pack_root / "orchestrator"
    for skill_md in _iter_skill_md([base / "skills"], pack_root, 4):
        _add_item(
            items,
            hub_root,
            pack_root,
            "skill",
            _skill_slug(skill_md),
            skill_md.parent,
            "convention:hub_orchestrator",
            file_cap=file_cap,
            bytes_cap=bytes_cap,
            counters=counters,
        )
    rules_dir = base / "rules"
    if rules_dir.is_dir():
        for f in rules_dir.iterdir():
            if f.suffix.lower() in {".mdc", ".md"} and f.is_file():
                _add_item(
                    items,
                    hub_root,
                    pack_root,
                    "rule",
                    _rule_slug(f),
                    f,
                    "convention:hub_orchestrator",
                    file_cap=file_cap,
                    bytes_cap=bytes_cap,
                    counters=counters,
                )
    agents_dir = base / "agents"
    if agents_dir.is_dir():
        for f in agents_dir.rglob("*"):
            if f.is_file() and f.suffix.lower() in {".md", ".yaml", ".yml"}:
                if _depth(pack_root, f) > 6:
                    continue
                _add_item(
                    items,
                    hub_root,
                    pack_root,
                    "agent",
                    _agent_slug(pack_root, f),
                    f,
                    "convention:hub_orchestrator",
                    file_cap=file_cap,
                    bytes_cap=bytes_cap,
                    counters=counters,
                )


def _scan_cursor(
    pack_root: Path,
    hub_root: Path,
    items: dict[tuple[str, str], ImportItem],
    counters: list[int],
    file_cap: int,
    bytes_cap: int,
) -> None:
    base = pack_root / ".cursor"
    for skill_md in _iter_skill_md([base / "skills"], pack_root, 4):
        _add_item(
            items,
            hub_root,
            pack_root,
            "skill",
            _skill_slug(skill_md),
            skill_md.parent,
            "convention:cursor_adapter",
            file_cap=file_cap,
            bytes_cap=bytes_cap,
            counters=counters,
        )
    rules_dir = base / "rules"
    if rules_dir.is_dir():
        for f in rules_dir.iterdir():
            if f.is_file() and f.suffix.lower() in {".mdc", ".md"}:
                _add_item(
                    items,
                    hub_root,
                    pack_root,
                    "rule",
                    _rule_slug(f),
                    f,
                    "convention:cursor_adapter",
                    file_cap=file_cap,
                    bytes_cap=bytes_cap,
                    counters=counters,
                )
    agents_dir = base / "agents"
    if agents_dir.is_dir():
        for f in agents_dir.rglob("*"):
            if f.is_file() and f.suffix.lower() in {".md", ".yaml", ".yml"}:
                _add_item(
                    items,
                    hub_root,
                    pack_root,
                    "agent",
                    _agent_slug(pack_root, f),
                    f,
                    "convention:cursor_adapter",
                    file_cap=file_cap,
                    bytes_cap=bytes_cap,
                    counters=counters,
                )


def _scan_claude_skills(
    pack_root: Path,
    hub_root: Path,
    items: dict[tuple[str, str], ImportItem],
    counters: list[int],
    file_cap: int,
    bytes_cap: int,
) -> None:
    base = pack_root / ".claude" / "skills"
    for skill_md in _iter_skill_md([base], pack_root, 4):
        _add_item(
            items,
            hub_root,
            pack_root,
            "skill",
            _skill_slug(skill_md),
            skill_md.parent,
            "convention:claude_adapter",
            file_cap=file_cap,
            bytes_cap=bytes_cap,
            counters=counters,
        )


def _scan_flat_skills(
    pack_root: Path,
    hub_root: Path,
    items: dict[tuple[str, str], ImportItem],
    counters: list[int],
    file_cap: int,
    bytes_cap: int,
    max_depth: int = 5,
) -> None:
    for skill_md in pack_root.rglob("SKILL.md"):
        parts = skill_md.relative_to(pack_root).parts
        if any(_skip_dir(p) for p in parts):
            continue
        if len(parts) > max_depth:
            continue
        _add_item(
            items,
            hub_root,
            pack_root,
            "skill",
            _skill_slug(skill_md),
            skill_md.parent,
            "convention:flat_skills",
            file_cap=file_cap,
            bytes_cap=bytes_cap,
            counters=counters,
        )


def _scan_flat_rules(
    pack_root: Path,
    hub_root: Path,
    items: dict[tuple[str, str], ImportItem],
    counters: list[int],
    file_cap: int,
    bytes_cap: int,
) -> None:
    for f in pack_root.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in {".mdc", ".md"}:
            continue
        rel_parts = f.relative_to(pack_root).parts
        if "rules" not in rel_parts or len(rel_parts) > 4:
            continue
        if any(_skip_dir(p) for p in rel_parts):
            continue
        _add_item(
            items,
            hub_root,
            pack_root,
            "rule",
            _rule_slug(f),
            f,
            "convention:flat_rules",
            file_cap=file_cap,
            bytes_cap=bytes_cap,
            counters=counters,
        )


def _scan_flat_agents(
    pack_root: Path,
    hub_root: Path,
    items: dict[tuple[str, str], ImportItem],
    counters: list[int],
    file_cap: int,
    bytes_cap: int,
) -> None:
    for f in pack_root.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in {".md", ".yaml", ".yml"}:
            continue
        rel_parts = f.relative_to(pack_root).parts
        if "agents" not in rel_parts or len(rel_parts) > 5:
            continue
        if any(_skip_dir(p) for p in rel_parts):
            continue
        _add_item(
            items,
            hub_root,
            pack_root,
            "agent",
            _agent_slug(pack_root, f),
            f,
            "convention:flat_agents",
            file_cap=file_cap,
            bytes_cap=bytes_cap,
            counters=counters,
        )


def discover_pack(
    pack_root: Path,
    hub_root: Path,
    *,
    max_files: int = DEFAULT_MAX_FILES,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> tuple[list[ImportItem], list[str]]:
    """Return items to import and warnings (e.g. cap exceeded)."""
    pack_root = pack_root.resolve()
    hub_root = hub_root.resolve()
    warnings: list[str] = []
    items: dict[tuple[str, str], ImportItem] = {}
    counters = [0, 0]

    if _load_manifest(pack_root):
        _discover_manifest(pack_root, hub_root, items, counters, max_files, max_bytes)
    else:
        scanners = (
            _scan_hub_orchestrator,
            _scan_cursor,
            _scan_claude_skills,
            _scan_flat_skills,
            _scan_flat_rules,
            _scan_flat_agents,
        )
        for scan in scanners:
            before = len(items)
            scan(pack_root, hub_root, items, counters, max_files, max_bytes)
            if counters[0] > max_files:
                warnings.append(f"discovery stopped: exceeded max_files ({max_files})")
                break
            if counters[1] > max_bytes:
                warnings.append(f"discovery stopped: exceeded max_bytes ({max_bytes})")
                break
            if len(items) == before and counters[0] > max_files * 0.9:
                pass

    if counters[0] > max_files:
        warnings.append(f"file count {counters[0]} exceeds cap {max_files}")
    if counters[1] > max_bytes:
        warnings.append(f"byte count {counters[1]} exceeds cap {max_bytes}")

    return sorted(items.values(), key=lambda i: (i.kind, i.slug)), warnings