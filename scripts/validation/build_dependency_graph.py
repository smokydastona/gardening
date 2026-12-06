"""Build a machine-readable repository reference and dependency graph."""

from __future__ import annotations

import ast
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "reports" / "DEPENDENCY_GRAPH.json"


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def tracked_files() -> list[Path]:
    return [ROOT / path for path in git("ls-files", "-z").split("\0") if path]


def package_import(module: str) -> str:
    if module.startswith("gardening"):
        return "src/" + module.replace(".", "/")
    return ""


def main() -> None:
    nodes: dict[str, dict] = {}
    references: list[dict] = []
    all_tracked = tracked_files()
    tracked_relatives = [path.relative_to(ROOT).as_posix() for path in all_tracked]

    for path in all_tracked:
        relative = path.relative_to(ROOT).as_posix()
        kind = "file"
        node = {
            "kind": kind,
            "path": relative,
            "python_imports": [],
            "markdown_links": [],
            "workflow_references": [],
        }
        if path.suffix == ".py" and path.is_file():
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError):
                tree = None
            if tree is not None:
                imports = []
                for statement in ast.walk(tree):
                    if isinstance(statement, ast.Import):
                        imports.extend(alias.name for alias in statement.names)
                    elif isinstance(statement, ast.ImportFrom) and statement.module:
                        imports.append(statement.module)
                node["python_imports"] = sorted(set(imports))
                for module in node["python_imports"]:
                    package_path = package_import(module)
                    if package_path:
                        references.append(
                            {
                                "source": relative,
                                "target": package_path,
                                "kind": "python-import",
                            }
                        )
        elif path.suffix == ".md" and path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
            for match in re.finditer(r"!?\[[^\]]*\]\(([^)]+)\)", text):
                target = match.group(1).strip().split()[0].strip("<>")
                if target.startswith(("http://", "https://", "#", "mailto:", "//")):
                    continue
                resolved = (path.parent / target.split("#", 1)[0]).resolve()
                if resolved.exists():
                    resolved_relative = resolved.relative_to(ROOT).as_posix()
                else:
                    resolved_relative = target
                node["markdown_links"].append(resolved_relative)
                references.append(
                    {
                        "source": relative,
                        "target": resolved_relative,
                        "kind": "markdown-link",
                    }
                )
        elif path.suffix in {".yml", ".yaml"} and path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
            targets = sorted(
                set(re.findall(r"uses:\s*([^\s]+)", text))
                | {candidate for candidate in tracked_relatives if candidate in text}
            )
            node["workflow_references"] = targets
            for target in targets:
                references.append(
                    {
                        "source": relative,
                        "target": target,
                        "kind": "workflow-action",
                    }
                )
        nodes[relative] = node

    report = {
        "schema_version": 1,
        "source_commit": git("rev-parse", "HEAD"),
        "tracked_file_count": len(nodes),
        "node_count": len(nodes),
        "reference_count": len(references),
        "nodes": nodes,
        "references": sorted(
            references,
            key=lambda reference: (
                reference["source"],
                reference["kind"],
                reference["target"],
            ),
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}: {len(nodes)} nodes, {len(references)} references")


if __name__ == "__main__":
    main()
