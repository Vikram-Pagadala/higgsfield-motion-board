#!/usr/bin/env python3
"""Offline storyboard planner that produces readable camera-motion prompt cards."""
import argparse
import json
import re
import sys
from pathlib import Path

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
FRAMINGS = {"extreme-wide", "wide", "medium", "close-up", "extreme-close-up"}
MOVEMENTS = {"locked", "pan", "tilt", "dolly", "orbit", "crane", "zoom", "handheld", "custom"}
PACES = {"still", "slow", "steady", "fast", "variable"}
FIELDS = {"id", "subject", "action", "setting", "lighting", "framing",
          "movement", "start", "end", "pace", "mood"}


class InvalidBoard(ValueError):
    pass


def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise InvalidBoard(f"duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def read_board(path):
    with Path(path).open("r", encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=unique_pairs)


def text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise InvalidBoard(f"{field}: expected non-empty text")
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise InvalidBoard(f"{field}: control characters are not allowed")
    return value.strip()


def fields(value, expected, field):
    if not isinstance(value, dict):
        raise InvalidBoard(f"{field}: expected object")
    missing, unknown = expected - value.keys(), value.keys() - expected
    if missing or unknown:
        raise InvalidBoard(f"{field}: missing {sorted(missing)}; unknown {sorted(unknown)}")


def validate(board):
    fields(board, {"title", "shots"}, "board")
    title = text(board["title"], "title")
    if not isinstance(board["shots"], list) or not board["shots"]:
        raise InvalidBoard("shots: expected non-empty array")
    seen, rows = set(), []
    for index, raw in enumerate(board["shots"]):
        context = f"shots[{index}]"
        fields(raw, FIELDS, context)
        row = {name: text(raw[name], f"{context}.{name}") for name in sorted(FIELDS)}
        if not ID.fullmatch(row["id"]):
            raise InvalidBoard(f"{context}.id: use letters, digits, underscores or hyphens")
        if row["id"] in seen:
            raise InvalidBoard(f"{context}: duplicate shot ID {row['id']}")
        seen.add(row["id"])
        for field, choices in (("framing", FRAMINGS), ("movement", MOVEMENTS), ("pace", PACES)):
            if row[field] not in choices:
                raise InvalidBoard(f"{context}.{field}: choose from {', '.join(sorted(choices))}")
        stationary = row["start"].casefold() == row["end"].casefold()
        if row["movement"] == "locked":
            if row["pace"] != "still" or not stationary:
                raise InvalidBoard(f"{context}: locked shot requires still pace and same start/end")
        else:
            if row["pace"] == "still":
                raise InvalidBoard(f"{context}: moving shot cannot have still pace")
            # Equal endpoint descriptions can be deliberate for an orbit/handheld loop.
            if stationary and row["movement"] not in {"orbit", "handheld", "custom"}:
                raise InvalidBoard(f"{context}: describe distinct start/end for this move")
        rows.append(row)
    return title, rows


def sentence(value):
    return value if value.endswith((".", "!", "?")) else value + "."


def cards(rows, shot_id=None):
    result = []
    for order, row in enumerate(rows, 1):
        if shot_id is not None and row["id"] != shot_id:
            continue
        camera = (
            f"Camera: {row['framing']} framing, locked at {row['start']}."
            if row["movement"] == "locked"
            else f"Camera: {row['framing']} framing, {row['movement']} motion "
                 f"at a {row['pace']} pace, from {row['start']} to {row['end']}."
        )
        prompt = " ".join([
            sentence(f"{row['subject']}: {row['action']}"),
            sentence(f"Setting: {row['setting']}"), sentence(f"Lighting: {row['lighting']}"),
            camera, sentence(f"Mood: {row['mood']}"),
        ])
        result.append({"order": order, "id": row["id"], "prompt": prompt,
                       "framing": row["framing"], "movement": row["movement"]})
    return result


def card_text(card):
    return f"Shot {card['order']:02d} [{card['id']}]\n{card['prompt']}"


def as_text(title, ordered):
    sections = [f"Motion board: {title} ({len(ordered)} shots)"]
    sections.extend(card_text(card) for card in ordered)
    return "\n\n".join(sections) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", help="Local JSON planning board")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--shot", metavar="ID", help="Select one shot by its exact ID, keeping its board number")
    parser.add_argument("--check-only", action="store_true", help="Validate without rendering prompts")
    args = parser.parse_args(argv)
    try:
        title, rows = validate(read_board(args.board))
        if args.shot is not None and not any(row["id"] == args.shot for row in rows):
            raise InvalidBoard(f"unknown shot ID: {args.shot!r}")
        if args.check_only:
            print(f"Valid: {len(rows)} shots")
        else:
            ordered = cards(rows, args.shot)
            if args.format == "json":
                print(json.dumps({"title": title, "cards": ordered}, ensure_ascii=False, indent=2))
            elif args.shot is not None:
                print(card_text(ordered[0]))
            else:
                sys.stdout.write(as_text(title, ordered))
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"Invalid: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
