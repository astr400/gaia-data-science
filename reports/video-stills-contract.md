# Contract: `exports/video_stills/<packet_id>/`

Stable layout for educational video stills. Science SSOT remains the handbook
(`writeups/handbook/`) and analysis figure scripts. Downstream PDF / Google Vids
assembly lives in sibling **gaia-explore** (not this repo).

## Layout

```
exports/video_stills/<packet_id>/
  scene_card.json
  media/scene_01_<role>.png
  ...
  README.md
```

## Packet catalog

| Phase | packet_id | Title | Handbook |
| --- | --- | --- | --- |
| 0 | `gaia_multiscale` | Gaia multiscale (stills bridge) | §§1.1–1.4, 2.3 |
| 1 | `dust_before_correction` | Dust before the correction | §§3.1, 4.1, 4.4 |
| 1 | `cluster_not_field` | One cluster is not the field | §§3.2, 3.4 |
| 1 | `ruwe_not_orbit` | RUWE is not an orbit | §§2.2, 5.3 |
| 2 | `local_wd_sequence` | Local white-dwarf sequence | §3.3 |
| 2 | `variables_have_latitude` | Variables have a latitude | §§5.1–5.2 |
| 2 | `moving_group_window` | A moving group is a window | §3.5 |
| 3 | `two_pipelines_one_star` | Two pipelines, one star | §§4.2–4.3 |

## Still kinds

Optional per-scene field `still_kind` (default `cmd_hexbin`):

| Kind | When |
| --- | --- |
| `cmd_hexbin` | Density CMD / colour–magnitude |
| `sky` | Sky footprint / healpix / latitude maps |
| `histogram` | 1-D distributions |
| `kiel` | \(T_{\mathrm{eff}}\)–\(\log g\) (Phot / Spec) |
| `scatter` | Point / contour planes that are not CMD hexbins |

**`two_pipelines_one_star` requires** `kiel` and `scatter` scenes in addition to any CMD panels.

## CLI

```bash
uv run export-video-stills --list
uv run export-video-stills --packet dust_before_correction
uv run export-video-stills --all
```

Implementation: [`gaia_common/export_video_stills.py`](../common/python/gaia_common/export_video_stills.py).

## Rules

1. **Copy** existing DPI~160 PNGs from `analyses/<id>/img/` (same sources as
   handbook gather). Do not invent new science plots for video packets.
2. For gathered handbook figures, set scene `n` from
   [`writeups/handbook/chC_figure_map.tex`](../writeups/handbook/chC_figure_map.tex)
   when Key findings prose disagrees with plotted \(N\).
3. Missing required `img/` PNG → fail with a path; run that analysis’s existing
   exporter, then re-export.
4. Do **not** rewrite handbook/paper TeX for this product.
5. Do **not** produce `packet.pdf`, Google Vids runbooks, Manim, or TTS here.
6. Do **not** break or replace `writeups/handbook/scripts/01_gather_figures.py`.

## `scene_card.json` (required fields)

| Field | Rule |
| --- | --- |
| `packet_id` | Matches directory name |
| `title` | Short educational title |
| `handbook_sections` | Handbook section numbers |
| `analysis_ids` | Analysis dirs that own the PNGs |
| `scenes[].index` | 1-based spoken order |
| `scenes[].figure` | Path relative to packet export root |
| `scenes[].n` | Integer; prefer figure concordance |
| `scenes[].narration_hook` | One sentence; no TAP/ADQL jargon |
| `scenes[].do_not_claim` | Explicit non-claims |
| `scenes[].source` | `{analysis_id, src_png}` under `analyses/<id>/` |

### Optional fields

| Field | Rule |
| --- | --- |
| `scenes[].still_kind` | One of `cmd_hexbin`, `sky`, `histogram`, `kiel`, `scatter` |
| `scenes[].n_note` | Split \(N\) or quota notes |
| `scenes[].subtitle` | Short beat line |

## Git

Packet trees under `exports/video_stills/*/` are gitignored (regenerable). Keep
[`exports/video_stills/README.md`](../exports/video_stills/README.md).
