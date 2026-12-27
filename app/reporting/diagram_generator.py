"""
Generates deterministic Mermaid.js diagram representations (architecture flowchart,
class/method structure, and file layout) from a project's spec and generated Python code.
"""

import ast
import re
from typing import Any, Dict, List, Set, Tuple


def _safe_id(value: str) -> str:
    """Convert an arbitrary path or identifier into a valid Mermaid node ID."""
    cleaned = re.sub(r"[^a-zA-Z0-9_]", "_", value)
    if not cleaned or cleaned[0].isdigit():
        cleaned = f"n_{cleaned}"
    return cleaned


def _escape_label(text: str) -> str:
    """Escape characters that break quoted Mermaid labels."""
    return text.replace('"', "'").replace("\n", " ").strip()


def _module_name_from_path(file_path: str) -> str:
    """Convert 'src/models.py' -> 'src.models', 'src/__init__.py' -> 'src'."""
    normalized = file_path.replace("\\", "/").strip("/")
    if normalized.endswith(".py"):
        normalized = normalized[:-3]
    if normalized.endswith("/__init__"):
        normalized = normalized[: -len("/__init__")]
    return normalized.replace("/", ".")


def _escape_seq_text(text: str) -> str:
    """Escape text for Mermaid sequenceDiagram messages."""
    cleaned = text.replace(":", " -").replace(";", ",").replace("\n", " ").replace('"', "'")
    return cleaned.strip()[:72]


def _short_expr(node: ast.AST) -> str:
    """Render a compact, readable label for an AST node."""
    try:
        unparsed = ast.unparse(node)
    except Exception:
        return "value"
    return unparsed.replace("\n", " ")[:48]


def _analyze_callable_steps(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> List[Dict[str, str]]:
    """
    Extract high-level human-readable working steps from a function/method AST:
    validation checks, raises, internal calls, state mutations, and returns.
    """
    steps: List[Dict[str, str]] = []
    for stmt in func_node.body:
        # Skip docstring
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
            continue
        if isinstance(stmt, ast.If):
            cond = _short_expr(stmt.test)
            raises = [
                sub.exc.func.id
                for sub in ast.walk(stmt)
                if isinstance(sub, ast.Raise)
                and isinstance(sub.exc, ast.Call)
                and isinstance(sub.exc.func, ast.Name)
            ]
            if raises:
                steps.append({"kind": "validate", "text": f"Check: {cond} -> raise {raises[0]}"})
            else:
                steps.append({"kind": "branch", "text": f"If {cond}"})
        elif isinstance(stmt, ast.Raise):
            exc_name = "Error"
            if isinstance(stmt.exc, ast.Call) and isinstance(stmt.exc.func, ast.Name):
                exc_name = stmt.exc.func.id
            elif isinstance(stmt.exc, ast.Name):
                exc_name = stmt.exc.id
            steps.append({"kind": "error", "text": f"Raise {exc_name}"})
        elif isinstance(stmt, ast.For) or isinstance(stmt, ast.AsyncFor):
            steps.append({"kind": "loop", "text": f"Loop for {_short_expr(stmt.target)} in {_short_expr(stmt.iter)}"})
        elif isinstance(stmt, ast.While):
            steps.append({"kind": "loop", "text": f"While {_short_expr(stmt.test)}"})
        elif isinstance(stmt, ast.Assign):
            target = _short_expr(stmt.targets[0]) if stmt.targets else "var"
            value = _short_expr(stmt.value)
            steps.append({"kind": "action", "text": f"{target} = {value}"})
        elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
            target = _short_expr(stmt.target)
            value = _short_expr(stmt.value)
            steps.append({"kind": "action", "text": f"{target} = {value}"})
        elif isinstance(stmt, ast.AugAssign):
            target = _short_expr(stmt.target)
            value = _short_expr(stmt.value)
            steps.append({"kind": "action", "text": f"Update {target} with {value}"})
        elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            steps.append({"kind": "call", "text": f"Call {_short_expr(stmt.value)}"})
        elif isinstance(stmt, ast.Return):
            val = _short_expr(stmt.value) if stmt.value is not None else "None"
            steps.append({"kind": "return", "text": f"Return {val}"})

    return steps[:8]


def _parse_python_module(code: str) -> Dict[str, Any]:
    """Extract classes, methods, attributes, functions, steps, and imports via AST."""
    info: Dict[str, Any] = {
        "classes": [],
        "functions": [],
        "imports": [],
        "syntax_error": None,
    }
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        info["syntax_error"] = str(exc)
        return info

    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                info["imports"].append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod:
                info["imports"].append(mod)
        elif isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
            args = [a.arg for a in node.args.args if a.arg != "self"]
            info["functions"].append({
                "name": node.name,
                "args": args,
                "is_async": isinstance(node, ast.AsyncFunctionDef),
                "doc": (ast.get_docstring(node) or "").splitlines()[0][:80] if ast.get_docstring(node) else "",
                "steps": _analyze_callable_steps(node),
            })
        elif isinstance(node, ast.ClassDef):
            bases = []
            for base in node.bases:
                if isinstance(base, ast.Name):
                    bases.append(base.id)
                elif isinstance(base, ast.Attribute):
                    bases.append(base.attr)

            methods = []
            attributes: Set[str] = set()
            for item in node.body:
                if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                    attributes.add(item.target.id)
                elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    args = [a.arg for a in item.args.args if a.arg != "self"]
                    methods.append({
                        "name": item.name,
                        "args": args,
                        "is_async": isinstance(item, ast.AsyncFunctionDef),
                        "doc": (ast.get_docstring(item) or "").splitlines()[0][:80] if ast.get_docstring(item) else "",
                        "steps": _analyze_callable_steps(item),
                    })
                    if item.name == "__init__":
                        for sub in ast.walk(item):
                            if (
                                isinstance(sub, ast.Assign)
                                and len(sub.targets) == 1
                                and isinstance(sub.targets[0], ast.Attribute)
                                and isinstance(sub.targets[0].value, ast.Name)
                                and sub.targets[0].value.id == "self"
                            ):
                                attributes.add(sub.targets[0].attr)

            info["classes"].append({
                "name": node.name,
                "bases": bases,
                "doc": (ast.get_docstring(node) or "").splitlines()[0][:80] if ast.get_docstring(node) else "",
                "methods": methods,
                "attributes": sorted(attributes),
            })

    return info


class DiagramGenerator:
    """Builds Mermaid diagrams for a generated project run."""

    @classmethod
    def generate_all(
        cls,
        spec: Dict[str, Any] | None = None,
        source_code: Dict[str, str] | None = None,
        test_code: Dict[str, str] | None = None,
        title: str | None = None,
    ) -> Dict[str, Any]:
        spec = spec or {}
        source_code = source_code or {}
        test_code = test_code or {}

        parsed_source = {
            path: _parse_python_module(code)
            for path, code in sorted(source_code.items())
            if path.endswith(".py")
        }
        parsed_tests = {
            path: _parse_python_module(code)
            for path, code in sorted(test_code.items())
            if path.endswith(".py")
        }

        architecture_mermaid = cls.generate_architecture_mermaid(
            spec=spec,
            source_code=source_code,
            test_code=test_code,
            parsed_source=parsed_source,
            parsed_tests=parsed_tests,
            title=title,
        )
        sequence_mermaid = cls.generate_working_sequence_mermaid(
            parsed_source=parsed_source,
            parsed_tests=parsed_tests,
        )
        logic_flow_mermaid = cls.generate_logic_flow_mermaid(
            parsed_source=parsed_source,
            spec=spec,
            title=title,
        )
        class_mermaid = cls.generate_class_mermaid(parsed_source)
        workflow_mermaid = cls.generate_overview_mermaid(
            spec=spec,
            source_code=source_code,
            test_code=test_code,
            title=title,
        )

        markdown_doc = cls.generate_markdown(
            title=spec.get("title") or title or "Project Architecture",
            sequence_mermaid=sequence_mermaid,
            logic_flow_mermaid=logic_flow_mermaid,
            architecture_mermaid=architecture_mermaid,
            class_mermaid=class_mermaid,
            workflow_mermaid=workflow_mermaid,
        )

        return {
            "sequence": sequence_mermaid,
            "logic_flow": logic_flow_mermaid,
            "architecture": architecture_mermaid,
            "class_diagram": class_mermaid,
            "overview": workflow_mermaid,
            "markdown": markdown_doc,
            "stats": {
                "source_modules": len(parsed_source),
                "test_modules": len(parsed_tests),
                "classes": sum(len(v["classes"]) for v in parsed_source.values()),
                "functions": sum(len(v["functions"]) for v in parsed_source.values()),
            },
        }

    @classmethod
    def generate_working_sequence_mermaid(
        cls,
        parsed_source: Dict[str, Dict[str, Any]],
        parsed_tests: Dict[str, Dict[str, Any]],
    ) -> str:
        """
        Build a Mermaid sequenceDiagram explaining how a caller interacts with
        the project at runtime, including validation errors, state updates, and returns.
        """
        lines: List[str] = [
            "sequenceDiagram",
            "    autonumber",
            "    actor User as Caller / User",
        ]

        participants: List[Tuple[str, str]] = []
        primary_entries: List[Tuple[str, Dict[str, Any], str]] = []  # (pid, method_or_fn, kind)

        for path, info in parsed_source.items():
            for c in info.get("classes", [])[:3]:
                pid = _safe_id(f"cls_{c['name']}")
                participants.append((pid, c["name"]))
                for m in c.get("methods", [])[:6]:
                    primary_entries.append((pid, m, "method"))
            if not info.get("classes") and info.get("functions"):
                mod_name = _module_name_from_path(path)
                pid = _safe_id(f"mod_{mod_name}")
                participants.append((pid, mod_name))
                for f in info.get("functions", [])[:6]:
                    primary_entries.append((pid, f, "function"))

        if not participants:
            lines.append("    participant App as Generated App")
            lines.append("    User->>App: Execute main workflow")
            lines.append("    App-->>User: Return result")
            return "\n".join(lines)

        for pid, label in participants:
            lines.append(f"    participant {pid} as {_escape_seq_text(label)}")

        for pid, item, kind in primary_entries[:8]:
            name = item["name"]
            args_str = ", ".join(item.get("args", [])[:3])
            steps = item.get("steps", [])
            valid_steps = [s for s in steps if s["kind"] == "validate"]
            action_steps = [s for s in steps if s["kind"] in ("action", "call", "loop", "branch")]
            return_steps = [s for s in steps if s["kind"] == "return"]

            if name == "__init__":
                lines.append(f"    User->>{pid}: Initialize({args_str})")
                if action_steps:
                    init_note = _escape_seq_text(action_steps[0]["text"])
                    lines.append(f"    Note over {pid}: {init_note}")
                lines.append(f"    {pid}-->>User: Ready instance")
                continue

            lines.append(f"    User->>{pid}: {name}({args_str})")
            if valid_steps:
                err_text = _escape_seq_text(valid_steps[0]["text"])
                lines.append(f"    alt Invalid input")
                lines.append(f"        {pid}--xUser: {err_text}")
                lines.append(f"    else Valid input")
                for st in action_steps[:2]:
                    lines.append(f"        {pid}->>{pid}: {_escape_seq_text(st['text'])}")
                if return_steps:
                    lines.append(f"        {pid}-->>User: {_escape_seq_text(return_steps[-1]['text'])}")
                else:
                    lines.append(f"        {pid}-->>User: Completed")
                lines.append("    end")
            else:
                for st in action_steps[:2]:
                    lines.append(f"    {pid}->>{pid}: {_escape_seq_text(st['text'])}")
                if return_steps:
                    lines.append(f"    {pid}-->>User: {_escape_seq_text(return_steps[-1]['text'])}")
                else:
                    lines.append(f"    {pid}-->>User: Completed")

        return "\n".join(lines)

    @classmethod
    def generate_logic_flow_mermaid(
        cls,
        parsed_source: Dict[str, Dict[str, Any]],
        spec: Dict[str, Any],
        title: str | None = None,
    ) -> str:
        """
        Build a flowchart explaining step-by-step internal execution logic
        for each core method/function in the generated codebase.
        """
        lines: List[str] = ["flowchart TD"]
        has_blocks = False
        block_idx = 0

        for path, info in parsed_source.items():
            items: List[Tuple[str, Dict[str, Any]]] = []
            for c in info.get("classes", [])[:2]:
                for m in c.get("methods", []):
                    if m["name"] == "__init__" and len(m.get("steps", [])) == 0:
                        continue
                    items.append((f"{c['name']}.{m['name']}", m))
            for f in info.get("functions", [])[:4]:
                items.append((f["name"], f))

            for label, item in items[:5]:
                steps = item.get("steps", [])
                if not steps:
                    continue
                has_blocks = True
                block_idx += 1
                sub_id = f"SG_{block_idx}"
                args_str = ", ".join(item.get("args", [])[:3])
                lines.append(f'    subgraph {sub_id}["{_escape_label(label)}({args_str})"]')
                prev_id = None
                for s_idx, st in enumerate(steps[:6]):
                    nid = f"B{block_idx}_S{s_idx}"
                    text = _escape_label(st["text"])[:58]
                    if st["kind"] in ("validate", "branch"):
                        lines.append(f'        {nid}{{"{text}"}}')
                    elif st["kind"] == "return":
                        lines.append(f'        {nid}(["{text}"])')
                    else:
                        lines.append(f'        {nid}["{text}"]')
                    if prev_id:
                        lines.append(f"        {prev_id} --> {nid}")
                    prev_id = nid
                lines.append("    end")

        if not has_blocks:
            proj_title = _escape_label(spec.get("title") or title or "Generated Project")
            lines.append(f'    START(["Input to {proj_title}"])')
            lines.append('    PROC["Execute Core Business Logic"]')
            lines.append('    OUT(["Return Output"])')
            lines.append("    START --> PROC --> OUT")

        return "\n".join(lines)

    @classmethod
    def generate_architecture_mermaid(
        cls,
        spec: Dict[str, Any],
        source_code: Dict[str, str],
        test_code: Dict[str, str],
        parsed_source: Dict[str, Dict[str, Any]],
        parsed_tests: Dict[str, Dict[str, Any]],
        title: str | None = None,
    ) -> str:
        """Build a module dependency flowchart showing src/, tests/, and external deps."""
        lines: List[str] = ["flowchart LR"]

        module_to_node: Dict[str, str] = {}
        node_labels: Dict[str, str] = {}

        # Register source modules
        src_nodes: List[str] = []
        for path in sorted(source_code.keys()):
            if not path.endswith(".py") or path.endswith("/__init__.py") or path == "__init__.py":
                continue
            nid = _safe_id(f"src_{path}")
            mod_name = _module_name_from_path(path)
            info = parsed_source.get(path, {})
            summary_parts = []
            if info.get("classes"):
                summary_parts.append(f"{len(info['classes'])} class(es)")
            if info.get("functions"):
                summary_parts.append(f"{len(info['functions'])} fn(s)")
            detail = f"\\n({', '.join(summary_parts)})" if summary_parts else ""
            node_labels[nid] = f"{_escape_label(path)}{detail}"
            module_to_node[mod_name] = nid
            src_nodes.append(nid)

        # If only __init__.py or non-py files exist, still show them
        if not src_nodes and source_code:
            for path in sorted(source_code.keys()):
                nid = _safe_id(f"src_{path}")
                node_labels[nid] = _escape_label(path)
                module_to_node[_module_name_from_path(path)] = nid
                src_nodes.append(nid)

        # Register test modules
        test_nodes: List[str] = []
        for path in sorted(test_code.keys()):
            if not path.endswith(".py") or path.endswith("/__init__.py") or path == "__init__.py":
                continue
            nid = _safe_id(f"test_{path}")
            info = parsed_tests.get(path, {})
            test_count = sum(1 for f in info.get("functions", []) if f["name"].startswith("test_"))
            detail = f"\\n({test_count} test(s))" if test_count else ""
            node_labels[nid] = f"{_escape_label(path)}{detail}"
            test_nodes.append(nid)

        if src_nodes:
            lines.append('    subgraph SRC["Source Modules (src/)"]')
            for nid in src_nodes:
                lines.append(f'        {nid}["{node_labels[nid]}"]')
            lines.append("    end")

        if test_nodes:
            lines.append('    subgraph TESTS["Test Suite (tests/)"]')
            for nid in test_nodes:
                lines.append(f'        {nid}["{node_labels[nid]}"]')
            lines.append("    end")

        # Edges between modules
        edges: Set[Tuple[str, str]] = set()
        external_deps: Set[str] = set()

        def _record_imports(from_nid: str, imports: List[str], track_external: bool):
            for imp in imports:
                if imp in module_to_node and module_to_node[imp] != from_nid:
                    edges.add((from_nid, module_to_node[imp]))
                    continue
                # Match prefix module (e.g., from src.models.Item -> src.models)
                matched = False
                for mod_name, target_nid in module_to_node.items():
                    if mod_name and (imp.startswith(mod_name + ".") or mod_name == imp):
                        if target_nid != from_nid:
                            edges.add((from_nid, target_nid))
                        matched = True
                        break
                if not matched and track_external:
                    top = imp.split(".")[0]
                    if top and top != "src":
                        external_deps.add(top)

        for path, info in parsed_source.items():
            if path.endswith("/__init__.py") and _safe_id(f"src_{path}") not in src_nodes:
                continue
            from_nid = _safe_id(f"src_{path}")
            if from_nid in node_labels:
                _record_imports(from_nid, info.get("imports", []), track_external=True)

        for path, info in parsed_tests.items():
            from_nid = _safe_id(f"test_{path}")
            if from_nid in node_labels:
                _record_imports(from_nid, info.get("imports", []), track_external=False)

        # Fallback if tests exist without explicit edges
        if test_nodes and src_nodes and not any(src_id in test_nodes for src_id, _ in edges):
            for tnid in test_nodes:
                edges.add((tnid, src_nodes[0]))

        # Show key external dependencies (limit to avoid clutter)
        ext_nodes: Dict[str, str] = {}
        for dep in sorted(external_deps)[:6]:
            enid = _safe_id(f"ext_{dep}")
            ext_nodes[dep] = enid

        if ext_nodes:
            lines.append('    subgraph EXT["Dependencies / Stdlib"]')
            for dep, enid in ext_nodes.items():
                lines.append(f'        {enid}(["{_escape_label(dep)}"])')
            lines.append("    end")
            for path, info in parsed_source.items():
                from_nid = _safe_id(f"src_{path}")
                if from_nid not in node_labels:
                    continue
                for imp in info.get("imports", []):
                    top = imp.split(".")[0]
                    if top in ext_nodes:
                        edges.add((from_nid, ext_nodes[top]))

        if not src_nodes and not test_nodes:
            proj_title = _escape_label(spec.get("title") or title or "Generated Project")
            lines.append(f'    ROOT["{proj_title}"]')
            for idx, fpath in enumerate(spec.get("file_structure", [])[:8]):
                fnid = _safe_id(f"spec_file_{idx}")
                lines.append(f'    {fnid}["{_escape_label(str(fpath))}"]')
                lines.append(f"    ROOT --> {fnid}")
        else:
            for src_id, dst_id in sorted(edges):
                lines.append(f"    {src_id} --> {dst_id}")

        return "\n".join(lines)

    @classmethod
    def generate_class_mermaid(cls, parsed_source: Dict[str, Dict[str, Any]]) -> str:
        """Build a Mermaid classDiagram from AST-parsed source modules."""
        lines: List[str] = ["classDiagram"]
        has_content = False
        known_classes: Set[str] = set()
        inheritance_edges: List[Tuple[str, str]] = []

        for path, info in parsed_source.items():
            for c in info.get("classes", []):
                cname = _safe_id(c["name"])
                known_classes.add(c["name"])
                has_content = True
                lines.append(f"    class {cname} {{")
                for attr in c.get("attributes", [])[:12]:
                    lines.append(f"        +{_safe_id(attr)}")
                for m in c.get("methods", [])[:15]:
                    mname = m["name"]
                    args_str = ", ".join(m["args"][:4])
                    lines.append(f"        +{mname}({args_str})")
                lines.append("    }")
                for base in c.get("bases", []):
                    inheritance_edges.append((_safe_id(base), cname))

        # Group top-level functions by module as stereotype classes if present
        for path, info in parsed_source.items():
            funcs = info.get("functions", [])
            if not funcs:
                continue
            has_content = True
            mod_label = _safe_id(_module_name_from_path(path))
            lines.append(f"    class {mod_label} {{")
            lines.append("        <<module>>")
            for f in funcs[:15]:
                args_str = ", ".join(f["args"][:4])
                lines.append(f"        +{f['name']}({args_str})")
            lines.append("    }")

        for base_id, child_id in inheritance_edges:
            if base_id != child_id:
                lines.append(f"    {base_id} <|-- {child_id}")

        if not has_content:
            lines.append("    class ProjectModule {")
            lines.append("        <<placeholder>>")
            lines.append("        +No Python classes or functions parsed")
            lines.append("    }")

        return "\n".join(lines)

    @classmethod
    def generate_overview_mermaid(
        cls,
        spec: Dict[str, Any],
        source_code: Dict[str, str],
        test_code: Dict[str, str],
        title: str | None = None,
    ) -> str:
        """Build a high-level functional architecture diagram from the project spec."""
        proj_title = _escape_label(spec.get("title") or title or "Generated Project")
        arch_pattern = _escape_label(spec.get("architecture_pattern") or "Modular Service Layer")
        features = spec.get("core_features") or spec.get("features") or []
        edge_cases = spec.get("edge_cases") or []

        lines: List[str] = [
            "flowchart TD",
            f'    PROJECT["{proj_title}\\n({arch_pattern})"]',
        ]

        if features:
            lines.append('    subgraph FEATURES["Core Features"]')
            for idx, feat in enumerate(features[:8]):
                fid = f"feat_{idx}"
                lines.append(f'        {fid}["{_escape_label(str(feat))[:55]}"]')
            lines.append("    end")
            lines.append("    PROJECT --> FEATURES")

        src_count = len([p for p in source_code if p.endswith(".py")])
        test_count = len([p for p in test_code if p.endswith(".py")])
        lines.append(f'    CODE["Implementation\\n{src_count} Python module(s)"]')
        lines.append(f'    QA["Verification\\n{test_count} Pytest file(s)"]')
        lines.append("    PROJECT --> CODE")
        lines.append("    CODE --> QA")

        if edge_cases:
            lines.append('    subgraph EDGES["Handled Edge Cases"]')
            for idx, ec in enumerate(edge_cases[:6]):
                eid = f"edge_{idx}"
                lines.append(f'        {eid}["{_escape_label(str(ec))[:55]}"]')
            lines.append("    end")
            lines.append("    QA --> EDGES")

        return "\n".join(lines)

    @staticmethod
    def generate_markdown(
        title: str,
        sequence_mermaid: str,
        logic_flow_mermaid: str,
        architecture_mermaid: str,
        class_mermaid: str,
        workflow_mermaid: str,
    ) -> str:
        """Bundle all generated Mermaid diagrams into a standalone Markdown document."""
        return (
            f"# {title} — Working & Architecture Diagrams\n\n"
            "> Auto-generated Mermaid diagrams explaining how the project works at runtime, "
            "its step-by-step logic, module dependencies, and class/function structure.\n\n"
            "## 1. How It Works — Runtime Execution Flow\n\n"
            f"```mermaid\n{sequence_mermaid}\n```\n\n"
            "## 2. Step-by-Step Internal Logic Flow\n\n"
            f"```mermaid\n{logic_flow_mermaid}\n```\n\n"
            "## 3. Module Dependency & Architecture Diagram\n\n"
            f"```mermaid\n{architecture_mermaid}\n```\n\n"
            "## 4. Class & Module Structure Diagram\n\n"
            f"```mermaid\n{class_mermaid}\n```\n\n"
            "## 5. High-Level Functional Overview\n\n"
            f"```mermaid\n{workflow_mermaid}\n```\n"
        )
