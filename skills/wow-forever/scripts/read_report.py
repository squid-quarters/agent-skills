"""Read the literal ForeverKit report from per-character SavedVariables."""

import argparse
import json
from pathlib import Path
import re


MAX_FILE_BYTES = 64 * 1024
# Accept only the subset written for this character table. Matching all input
# prevents a second, escaped key or an expression from hiding a conflicting value.
TOKEN = re.compile(
    r'(?P<skip>\s+|--(?!\[=*\[)[^\r\n]*)'
    r'|(?P<string>"[^"\\\r\n]*")'
    r'|(?P<scalar>[0-9]+|true|false|nil)'
    r'|(?P<syntax>ForeverKitCharacter|[][{},;=])'
)
UNSIGNED = re.compile(r"[0-9]{1,10}")
CLASS_TOKEN = re.compile(r"[A-Z]{1,20}")


def tokens(source):
    offset = 0
    while offset < len(source):
        match = TOKEN.match(source, offset)
        if not match:
            raise ValueError("Unsupported SavedVariables syntax")
        offset = match.end()
        if match.lastgroup != "skip":
            yield match[0]


def read_literal(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("SavedVariables file exceeds the size limit")
    stream = tokens(data.decode("utf-8-sig"))
    report = None

    def expect(symbol):
        if next(stream, None) != symbol:
            raise ValueError("Unexpected SavedVariables token")

    def table(depth):
        nonlocal report
        if depth > 16:
            raise ValueError("Unexpected nesting")
        value = next(stream, None)
        while value != "}":
            key = None
            if value == "[":
                key = next(stream, "")
                if not (key.startswith('"') or key.isdigit()):
                    raise ValueError("Unsupported table key")
                expect("]")
                expect("=")
                value = next(stream, None)
            if depth == 1 and key == '"report"':
                if report is not None or not value or not value.startswith('"'):
                    raise ValueError("Ambiguous or malformed report field")
                report = value[1:-1]
            elif value == "{":
                table(depth + 1)
            elif not value or not (value.startswith('"') or value.isdigit() or value in ("true", "false", "nil")):
                raise ValueError("Unsupported field value")
            separator = next(stream, None)
            if separator == "}":
                return
            if separator not in (",", ";"):
                raise ValueError("Missing table separator")
            value = next(stream, None)

    expect("ForeverKitCharacter")
    expect("=")
    expect("{")
    table(1)
    if report is None or list(stream) not in ([], [";"]):
        raise ValueError("Missing report or unexpected SavedVariables data")
    return report


def number(value):
    if UNSIGNED.fullmatch(value):
        result = int(value)
        if result <= 0xFFFFFFFF:
            return result
    raise ValueError("Invalid unsigned integer")


def live_action(value):
    if value in ("empty", "other", "macro"):
        return {"type": value}
    if value.startswith(("s", "i")):
        action_id = number(value[1:])
        if action_id > 0:
            return {"type": "spell" if value[0] == "s" else "item", "id": action_id}
    raise ValueError("Invalid live action")


def parse_report(report):
    version, build, class_token, spec_group, records = report.split("|")
    game_build = number(build)
    if version != "FK1" or game_build == 0 or not CLASS_TOKEN.fullmatch(class_token) or spec_group not in ("1", "2"):
        raise ValueError("Invalid report header")

    allowed_slots = set(range(1, 73)) | set(range(145, 181))
    if class_token == "WARRIOR":
        allowed_slots.update(range(73, 109))

    slots = []
    seen_slots = set()
    for record in records.split(";") if records else ():
        slot, approved, live, availability = record.split(",")
        physical_slot = number(slot)
        approved_spell_id = number(approved)
        if physical_slot not in allowed_slots or physical_slot in seen_slots:
            raise ValueError("Invalid or duplicate physical slot")
        valid_availability = ("known", "unknown") if approved_spell_id else ("none",)
        if availability not in valid_availability:
            raise ValueError("Invalid approved spell availability")
        seen_slots.add(physical_slot)
        slots.append({
            "physical_slot": physical_slot,
            "approved_spell_id": approved_spell_id,
            "live_action": live_action(live),
            "approved_spell_availability": availability,
        })

    return {
        "status": "ok",
        "report_version": version,
        "game_build": game_build,
        "class_token": class_token,
        "spec_group": int(spec_group),
        "slots": slots,
    }


class ReportParser(argparse.ArgumentParser):
    def error(self, message):
        print(json.dumps({"status": "invalid_arguments"}))
        raise SystemExit(2)


def main():
    parser = ReportParser(prog="read_report.py", description=__doc__)
    parser.add_argument("path", help="Path to the per-character ForeverKit.lua SavedVariables file")
    args = parser.parse_args()
    try:
        report = parse_report(read_literal(Path(args.path)))
    except OSError:
        print(json.dumps({"status": "report_unreadable"}))
        return 1
    except ValueError:
        print(json.dumps({"status": "invalid_report"}))
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
