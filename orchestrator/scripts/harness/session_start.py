#!/usr/bin/env python3
"""sessionStart — inject hub harness context (fail-open)."""
from __future__ import annotations

import json
import sys
from pathlib import Path


CONTEXT = """\
Install: first read setting/README.md and the other files in setting/. Then build the environment from orchestrator/.
Generic index: AGENTS.md. Instance routing: setting/ROUTING.md. Instance guardrails: setting/GUARDRAILS.md.
cwd = hub root.
Init scripts: bootstrap and harness in orchestrator/scripts/. Multi-repo sync: orchestrator/scripts/sync_repos + skill sync-repos. New permanent script → AskQuestion before writing.
Generic memory: orchestrator/memory/MEMORY.md. Instance wings: setting/MEMORY.md. Handoff: orchestrator/memory/HANDOFF.md.
Skills: the AI finds them in the host adapter paths. Those paths are links to orchestrator/skills/ and setting/skills/. Catalog: orchestrator/skills/README.md (caveman, ultracave, megacave, asd-ste100, no-ai-slop, sync-repos).
Task contracts of this instance: setting/SUBAGENTS.md.
Close of work: clean /tmp if the session wrote files there.
Commit only on request; never force push; do not commit clones in repos/ on the parent, except exceptions in setting/GUARDRAILS.md.
Init: setting/INIT.md and setting/init.json. If started=false, tell the user how to start the template. Offer tutorial or skip. Likely trigger: Iniciar template, or an equivalent in any language. Do not ask start languages until init starts.
Tutorial: setting/TUTORIAL.md. Each step can be skipped. Skip the tutorial still runs required config.
Languages: setting/LANGUAGE.md and setting/language.json. Defaults: en-US. Ask a repo writing language only when that repo is installed, one repo at a time.
Chat: caveman. Opt-in: ultracave, megacave. File prose: asd-ste100. Slop: no-ai-slop. Chat = chat. Hub files = template. Child repo = repos[id].
Harness smoke: python3 orchestrator/scripts/harness/smoke_routing.py
"""


def _hub_root() -> Path:
    here = Path(__file__).resolve()
    for candidate in (here.parent, *here.parents):
        if (candidate / "AGENTS.md").is_file() and (
            candidate / "setting" / "repos.manifest.json"
        ).is_file():
            return candidate
    raise FileNotFoundError("hub root missing")


def _language_blurb() -> str:
    try:
        root = _hub_root()
        path = root / "setting" / "language.json"
        if not path.is_file():
            return (
                "Language: setting/language.json missing. "
                "Ask chat and template languages. Default: en-US. "
                "Ask each repo language only at that repo's install."
            )
        data = json.loads(path.read_text(encoding="utf-8"))
        chat = data.get("chat") or data.get("primary") or "en-US"
        template = data.get("template") or data.get("primary") or "en-US"
        repos = data.get("repos") if isinstance(data.get("repos"), dict) else {}
        asked = bool(data.get("asked"))
        repos_txt = ",".join(f"{k}={v}" for k, v in sorted(repos.items())) or "(none)"
        if not asked:
            return (
                f"Language: asked=false; chat={chat}; template={template}; repos={repos_txt}. "
                "Do not ask start languages until the user starts the template. Default: en-US."
            )
        return (
            f"Language: asked=true; chat={chat}; template={template}; repos={repos_txt}. "
            "Chat in chat. Hub files in template. Each child repo in repos[id]. "
            "If a cloned repo has no repos[id], ask that repo before writing it."
        )
    except Exception:
        return "Language: read failed (fail-open). Default: en-US."


def _init_blurb() -> str:
    try:
        root = _hub_root()
        path = root / "setting" / "init.json"
        if not path.is_file():
            return (
                "Init: setting/init.json missing. "
                "Tell the user how to start the template. Offer tutorial or skip. "
                "Trigger: Iniciar template, or an equivalent in any language."
            )
        data = json.loads(path.read_text(encoding="utf-8"))
        started = bool(data.get("started"))
        tutorial = str(data.get("tutorial") or "pending")
        first_repo = bool(data.get("first_repo"))
        if not started:
            return (
                f"Init: started=false; tutorial={tutorial}; first_repo={str(first_repo).lower()}. "
                "Tell the user how to start the template. Offer start with the tutorial or skip the tutorial. "
                "Skip still runs required configuration. "
                "Start-with-tutorial trigger: Iniciar template, or an equivalent in any language. "
                "Do not run the tutorial until that start."
            )
        return (
            f"Init: started=true; tutorial={tutorial}; first_repo={str(first_repo).lower()}."
        )
    except Exception:
        return "Init: read failed (fail-open). See setting/INIT.md."


def _handoff_blurb() -> str:
    """Fail-open: if HANDOFF.md exists, add the first useful lines."""
    try:
        root = _hub_root()
        path = root / "orchestrator" / "memory" / "HANDOFF.md"
        if not path.is_file():
            return (
                "Handoff: file missing — use only the map "
                "(orchestrator/memory/MEMORY.md)."
            )
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        # Header + session table + first bullets (cap ~12 lines)
        keep: list[str] = []
        for line in lines[:40]:
            keep.append(line)
            if len(keep) >= 12 and line.startswith("## Next"):
                break
        body = "\n".join(keep[:18]).strip()
        return "Current handoff (orchestrator/memory/HANDOFF.md):\n" + body
    except Exception:
        return "Handoff: read failed (fail-open) — see orchestrator/memory/MEMORY.md."


def _ensure_host() -> str:
    """First action: detect IDE/AI and apply only this host's adapter."""
    try:
        import subprocess

        root = _hub_root()
        script = root / "orchestrator" / "scripts" / "bootstrap.sh"
        if not script.is_file():
            return "Host: bootstrap.sh missing — adapter not applied."
        proc = subprocess.run(
            ["bash", str(script), "--host-only"],
            cwd=str(root),
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        host_path = root / "setting" / "host.json"
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "").strip().splitlines()
            tail = err[-1] if err else f"exit {proc.returncode}"
            return f"Host: bootstrap --host-only failed ({tail})."
        if host_path.is_file():
            host = json.loads(host_path.read_text(encoding="utf-8"))
            ide = host.get("ide", "unknown")
            ai = host.get("ai", "unknown")
            return f"Current host: IDE={ide}; AI={ai}. Adapter in setting/host.json."
        return "Host: setting/host.json missing after bootstrap --host-only."
    except Exception:
        return "Host: detection failed (fail-open). Run ./orchestrator/scripts/bootstrap.sh --host-only."


def main() -> int:
    try:
        sys.stdin.read()
    except Exception:
        pass
    ctx = (
        CONTEXT.strip()
        + "\n\n"
        + _ensure_host()
        + "\n\n"
        + _init_blurb()
        + "\n\n"
        + _language_blurb()
        + "\n\n"
        + _handoff_blurb()
    )
    out = {"additional_context": ctx}
    sys.stdout.write(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
