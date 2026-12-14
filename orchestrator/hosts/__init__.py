"""Host detection and adapter materialization."""
from orchestrator.hosts.apply import apply_profile, should_keep_empty_sandbox
from orchestrator.hosts.detect import (
    detect_host,
    foreign_adapter_paths,
    load_registry,
    resolve_host_entry,
)

__all__ = [
    "apply_profile",
    "detect_host",
    "foreign_adapter_paths",
    "load_registry",
    "resolve_host_entry",
    "should_keep_empty_sandbox",
]