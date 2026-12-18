# Video stills exports

Regenerable handbook-quality PNG packets for educational video packs
(consumed later by sibling gaia-explore). Science SSOT remains the handbook
and analysis figure scripts.

```bash
uv run export-video-stills --list
uv run export-video-stills --packet dust_before_correction
uv run export-video-stills --all
```

Contract: [`reports/video-stills-contract.md`](../../reports/video-stills-contract.md).

Packet trees (`scene_card.json`, `media/`, packet `README.md`) are gitignored —
always regenerate with the CLI. Do not assemble `packet.pdf`, Manim, or TTS here.
