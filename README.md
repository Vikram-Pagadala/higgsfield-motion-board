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
python -m unittest discover -s tests -v
```

Expected validation: `Valid: 3 shots`. Copy the text of one card into the interface yourself after choosing the actual model and its controls.

Run `python motion_board.py examples/coastal.json --shot wheel` to print just the card below.
`--shot ID` validates the whole board and keeps the original shot number. Add `--format json`
for a one-card report. An unknown ID exits with status 1. Use `--check-only` separately.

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

## Framing and pace glossary

**Framing** describes how much of the scene fits in the picture. **Pace** describes how quickly the camera moves. A train can race through a `still` shot. A camera can make a `slow` move around a parked train.

The [model railway board](examples/railway.json) pairs each framing with one possible pace. You can mix the two columns to plan other shots.

| Shot ID | Framing | Camera pace |
| --- | --- | --- |
| `valley` | `extreme-wide` shows the whole valley. The train is a speck between the hills. | `still` keeps the camera locked as the train enters the scene. |
| `bridge` | `wide` fits the entire train and the bridge it crosses. | A `steady` pan follows the train at an even rate. |
| `cab` | `medium` shows the driver from the waist up, with the cab window still in view. | A `slow` glide past the window gives us time to catch the driver's wave. |
| `signal` | `close-up` fills the picture with the signal arm. The rest of the station drops out of view. | A `fast` tilt follows the arm as it snaps up. |
| `wheel` | `extreme-close-up` isolates a single pin on the wheel. Even the rim falls outside the frame. | A `variable` move starts briskly and slows to a crawl near the pin. |

From the repository root, validate the board, inspect one card and run the tests.

```sh
python motion_board.py examples/railway.json --check-only
python motion_board.py examples/railway.json --shot signal
python -m unittest discover -s tests -v
```

Expect `Valid: 5 shots`, then `Shot 04 [signal]` with `close-up framing, tilt motion at a fast pace`.

## Why Higgsfield-oriented?

Higgsfield's official [camera-control catalog](https://higgsfield.ai/camera-controls) and [DoP workflow guide](https://higgsfield.ai/creator-hub/help-center/ai-models/how-do-i-use-dop) demonstrate the value of specific cinematic motion and model-side controls. The labels here are generic filmmaking terms for **planning**, not a provider preset catalog, model parameter schema, or exact model support list. Settings and preset availability vary; verify in the current interface and use the model's controls where available. The tool does no media generation, preset selection, credit calculation, or upload.

## Contribute

See [CONTRIBUTING](CONTRIBUTING.md) and [roadmap](ROADMAP.md). Original, non-confidential motion-board examples and tested improvements are welcome.
