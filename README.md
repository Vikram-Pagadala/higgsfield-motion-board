# Higgsfield Motion Board

**Plan the camera move before writing the prompt.**

An independent, offline storyboard CLI for creators preparing image-to-video and motion prompts. Not affiliated with or endorsed by Higgsfield. No API key, account, generation or network calls.

Keeping subject, framing and camera intent separate makes a prompt easier to review, copy and iterate. This tool transforms an ordered planning board into individual text cards and provides a simple consistency check before sending a prompt anywhere.

## Quickstart

Python 3.10+; no third-party dependencies.

```sh
python motion_board.py examples/coastal.json --check-only
python motion_board.py examples/coastal.json > prompt-cards.txt
python motion_board.py examples/coastal.json --format json > prompt-cards.json
python motion_board.py examples/coastal.json --shot wheel
python motion_board.py examples/coastal.json --shot wheel --format json
python -m unittest discover -s tests -v
```

Expected validation: `Valid: 3 shots`. Copy the text of one card into the interface yourself after choosing the actual model and its controls.

Use `--shot ID` to select one card by its exact, case-sensitive ID. The CLI validates the whole board first. The selected card keeps its original number in text and its `order` in the JSON `cards` array. An unknown ID exits with status 1. With `--check-only`, the CLI also checks that the ID exists and still reports the full board count.

Example card for `--shot wheel`:

```text
Shot 02 [wheel]
A potter's hands: slowly shape a clay bowl. Setting: a wooden workbench beside a window. Lighting: diffused daylight. Camera: close-up framing, dolly motion at a slow pace, from edge of the workbench to directly beside the bowl. Mood: warm and tactile.
```

## Board format

Copy `examples/coastal.json`; replace its title and shots. The order in the JSON array is preserved. Every field is required, one line of nonempty text.

| Field | Purpose |
| --- | --- |
| `id` | Unique identifier using letters, digits, underscores, hyphens |
| `subject`, `action` | Main subject and intended action |
| `setting`, `lighting`, `mood` | Context, light, visual mood |
| `framing` | extreme-wide, wide, medium, close-up, extreme-close-up |
| `movement` | locked, pan, tilt, dolly, orbit, crane, zoom, handheld, custom |
| `start`, `end` | Descriptions of the initial/final camera relationship (for custom, describe the intended move here) |
| `pace` | still, slow, steady, fast, variable |

The checker requires a locked shot to have still pace and matching start/end descriptions. Moving shots need a non-still pace, and most require distinct endpoints; orbit, handheld and custom may deliberately loop. This is an editorial consistency rule, not a physical motion simulator. If a prompt contains contradictory prose, manual review is still necessary.

Exit status: 0 = validated; 1 = invalid input or unreadable file; 2 = command usage error. Text is copy-ready; JSON supports scripting without parsing the printed text. Input is not executed, and the only file read is the explicit JSON board.

## Why Higgsfield-oriented?

Higgsfield's official [camera-control catalog](https://higgsfield.ai/camera-controls) and [DoP workflow guide](https://higgsfield.ai/creator-hub/help-center/ai-models/how-do-i-use-dop) demonstrate the value of specific cinematic motion and model-side controls. The labels here are generic filmmaking terms for **planning**, not a provider preset catalog, model parameter schema, or exact model support list. Settings and preset availability vary; verify in the current interface and use the model's controls where available. The tool does no media generation, preset selection, credit calculation, or upload.

## Contribute

See [CONTRIBUTING](CONTRIBUTING.md) and [roadmap](ROADMAP.md). Original, non-confidential motion-board examples and tested improvements are welcome.
