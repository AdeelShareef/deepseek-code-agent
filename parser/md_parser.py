"""Turns the two architecture .md files into one structured JSON spec."""
import json
import re
from pathlib import Path

REQ_RE = re.compile(r"\b((?:N?FR|ASR)-\d+)\b")
COMP_RE = re.compile(r"\b([A-Z][A-Za-z]+Component)\b")
PLANT_RE = re.compile(r"```plantuml\s*\n(.*?)```", re.S)


def split_sections(text: str) -> dict:
    """Split markdown into {heading: body} using '#' headings (code fences kept)."""
    sections, current, buf, in_code = {}, "preamble", [], False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
        if not in_code and re.match(r"^#{1,3}\s+\S", line):
            sections[current] = "\n".join(buf).strip()
            current, buf = line.lstrip("#").strip(), []
        else:
            buf.append(line)
    sections[current] = "\n".join(buf).strip()
    return {k: v for k, v in sections.items() if v}


def parse_documentation(text: str) -> dict:
    sections = split_sections(text)
    requirements = {}
    for line in text.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if cells and REQ_RE.fullmatch(cells[0]):
                requirements[cells[0]] = cells[1] if len(cells) > 1 else ""
    for rid in REQ_RE.findall(text):
        requirements.setdefault(rid, "")
    components = {}
    for m in re.finditer(r"^\s*[*-]\s+([A-Z][A-Za-z]+Component):\s*(.+)$", text, re.M):
        components[m.group(1)] = m.group(2).strip()
    for name in COMP_RE.findall(text):
        components.setdefault(name, "")
    assumptions = [l.strip() for l in text.splitlines() if re.match(r"^A\d+:", l.strip())]
    return {
        "summary": sections.get("A. Executive Summary", "")[:600],
        "requirements": requirements,
        "components": components,
        "assumptions": assumptions,
        "section_titles": list(sections.keys()),
    }


def _view_kind(name: str) -> str:
    for key in ("UseCase", "Class", "Object", "State", "Activity", "Sequence",
                "Collaboration", "Package", "Component", "Deployment", "Container"):
        if name.startswith(key):
            return key
    return "Other"


def _extract_elements(src: str) -> dict:
    el = {}
    actors = re.findall(r'^\s*actor\s+(\w+)', src, re.M)
    if actors: el["actors"] = actors
    ucs = re.findall(r'usecase\s+"([^"]+)"', src)
    if ucs: el["use_cases"] = ucs
    classes = {}
    for m in re.finditer(r'class\s+(\w+)\s*\{(.*?)\}', src, re.S):
        classes[m.group(1)] = [l.strip() for l in m.group(2).splitlines() if l.strip()]
    if classes: el["classes"] = classes
    states = re.findall(r'^\s*state\s+(\w+)', src, re.M)
    if states: el["states"] = states
    trans = re.findall(r'^\s*(\S+)\s*-->\s*(\S+)\s*(?::\s*(.+))?$', src, re.M)
    if trans and states: el["transitions"] = [{"from": a, "to": b, "event": (c or "").strip()} for a, b, c in trans]
    parts = re.findall(r'^\s*(?:participant|actor)\s+(\w+)', src, re.M)
    if parts and "actors" not in el or ("sequence" in src.lower() or "->>" in src):
        if parts: el["participants"] = parts
    msgs = re.findall(r'^\s*(\w+)\s*-+>>?\s*(\w+)\s*:\s*(.+)$', src, re.M)
    if msgs: el["messages"] = [{"from": a, "to": b, "text": t.strip()} for a, b, t in msgs]
    nodes = re.findall(r'^\s*(?:node|artifact|package)\s+(\w+)', src, re.M)
    if nodes: el["nodes"] = nodes
    return el


def parse_views(text: str) -> dict:
    # map each diagram to the architecture view heading above it
    views, current_view = [], "Unknown"
    pos = 0
    headings = [(m.start(), m.group(1)) for m in re.finditer(r"^##\s+(\w+View)\s*$", text, re.M)]
    for m in PLANT_RE.finditer(text):
        for start, h in headings:
            if start < m.start():
                current_view = h
        src = m.group(1).strip()
        name_m = re.search(r"@startuml\s+(\w+)", src)
        name = name_m.group(1) if name_m else f"Diagram{len(views)+1}"
        views.append({"name": name, "view": current_view, "type": _view_kind(name),
                      "elements": _extract_elements(src), "plantuml": src})
    return {"diagram_count": len(views), "diagrams": views}


def build_spec(doc_path, view_path) -> dict:
    doc = Path(doc_path).read_text(encoding="utf-8")
    view = Path(view_path).read_text(encoding="utf-8")
    spec = {"documentation": parse_documentation(doc), "views": parse_views(view)}
    return spec


def build_spec_json(doc_path, view_path, out_path=None) -> str:
    s = json.dumps(build_spec(doc_path, view_path), indent=2, ensure_ascii=False)
    if out_path:
        Path(out_path).write_text(s, encoding="utf-8")
    return s
