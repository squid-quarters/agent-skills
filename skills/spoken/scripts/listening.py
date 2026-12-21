"""Review structural distractions before synthesizing an English listening edition."""

import re

import reader

# These are prompts for an editor, never deletion rules.
REFERENCE_SECTION = re.compile(
    r"(?:table of contents|contents|list of (?:figures|tables)|endnotes|footnotes|"
    r"notes and references|references|bibliography|works cited|index)\s*[:.]?", re.I)
FLAGS = (
    ("possible reference heading", re.compile(
        r"^(?:table of contents\b|(?:contents|(?:end|foot)notes|references|bibliography|works cited)[:.]?$)", re.I)),
    ("inline note", re.compile(r"\b(?:footnote|endnote|note)\s*\d+\b", re.I)),
    ("page furniture", re.compile(r"^(?:page\s+)?\d+(?:\s*(?:of|/)\s*\d+)?$|(?:\.{3,}|…+)\s*(?:[ivxlcdm]+|\d+)$", re.I)),
    ("note or caption", re.compile(
        r"^(?:(?:footnote|endnote|note|fig(?:ure)?\.?|table|chart|source)\s*(?:\d+\b|:)|[¹²³⁴⁵⁶⁷⁸⁹])", re.I)),
    ("citation or link", re.compile(
        r"\[\s*\d+(?:\s*[,–—-]\s*\d+)*\s*\]|[⁰¹²³⁴⁵⁶⁷⁸⁹]+|https?://|\bdoi:|"
        r"\([^()\n]{1,90},\s*(?:19|20)\d\d[a-z]?\)", re.I)),
    ("visual reference", re.compile(
        r"\b(?:see (?:above|below)|(?:fig(?:ure)?\.?|table|chart|page)\s*\d+\b)", re.I)),
)


def draft(doc):
    changes = {}
    for section in doc["sections"]:
        if REFERENCE_SECTION.fullmatch(section["heading"].strip()):
            changes[section["id"]] = dict(action="review", reason="possible reference section")
            continue
        for passage in section["passages"]:
            for reason, pattern in FLAGS:
                if pattern.search(passage["text"].strip()) or pattern.search(passage["narration"].strip()):
                    changes[passage["id"]] = dict(action="review", reason=reason)
                    break
    return dict(version=1, source=reader.fingerprint(doc), changes=changes)


def apply(doc, edit):
    reader.fields(edit, ("version", "source", "changes"))
    reader.version(edit)
    reader.need(edit["source"] == reader.fingerprint(doc), "Source changed. Draft a new edit.")
    reader.need(isinstance(edit["changes"], dict), "Expected a changes object keyed by ID")
    pending = edit["changes"].copy()
    flags = draft(doc)["changes"]

    def decision(key, passage=False):
        if key not in pending:
            reader.need(key not in flags, f"{key} needs editorial review")
            return "keep", None
        change = pending.pop(key)
        reader.fields(change, ("action",), ("reason", "text", "narration", "retain"))
        action = change["action"]
        reader.need(action != "review", f"{key} needs editorial review")
        if action == "rewrite" and passage:
            reader.fields(change, ("action", "text"), ("reason", "narration", "retain"))
            reader.need(type(change.get("retain", False)) is bool, f"{key} needs a boolean retain")
        else:
            reader.fields(change, ("action",), ("reason",))
            reader.need(action in ("keep", "reference", "drop"), f"Invalid action for {key}")
        return action, change

    sections, references = [], []
    for section in doc["sections"]:
        action, _ = decision(section["id"])
        if action != "keep":
            if action == "reference":
                references.append(section)
            continue
        spoken, silent = [], []
        for passage in section["passages"]:
            action, change = decision(passage["id"], passage=True)
            if action == "reference" or (action == "rewrite" and change.get("retain")):
                silent.append(passage)
            if action == "rewrite":
                text = change["text"]
                spoken.append(dict(passage, text=text, narration=change.get("narration", text)))
            elif action == "keep":
                spoken.append(passage)
        if spoken:
            sections.append(dict(section, passages=spoken))
        if silent:
            references.append(dict(section, passages=silent))
    reader.need(not pending, "Unknown IDs or changes inside a removed section: " + ", ".join(pending))
    reader.need(sections, "No spoken passages remain")
    return reader.plan(dict(doc, sections=sections)), references


def start(doc, root):
    reader.write(root / "source.json", doc)
    reader.write(root / "edits.json", draft(doc))


def preview(doc, references, root):
    reader.write(root / "plan.json", doc)
    reader.write(root / "references.json", references)
    script = "\n\n".join(p["narration"] for p in reader.passages(doc))
    (root / "narration.txt").write_text(script + "\n", encoding="utf-8")
