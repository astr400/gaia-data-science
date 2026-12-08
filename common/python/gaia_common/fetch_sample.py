"""CLI: fetch a representative Gaia DR4 ``gaia_source`` sample in small quests."""

from __future__ import annotations

import argparse
import sys

from gaia_common.paths import analysis_paths
from gaia_common.sample import (
    DEFAULT_COLOUR_ERROR_MAX,
    DEFAULT_N_PIXELS,
    DEFAULT_PARALLAX_OVER_ERROR_MIN,
    DEFAULT_PIXELS_PER_QUERY,
    ONE_PERCENT_N_PIXELS,
    SampleConfig,
    build_count_adql,
    build_sample_adql,
    fetch_sample,
    list_cached_chunks,
)
from gaia_common.tap import run_adql


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Fetch every gaia_source star passing the cuts inside a random set of HEALPix "
            "level-8 pixels; cache each batch under GAIA_DS_CACHE_ROOT/<id>/chunks/ and "
            "assemble the sample Parquet."
        ),
    )
    parser.add_argument(
        "--analysis-id",
        default="01-poc-hr-diagram",
        help="Analysis folder under analyses/ (default: 01-poc-hr-diagram)",
    )
    parser.add_argument(
        "--n-pixels",
        type=int,
        default=DEFAULT_N_PIXELS,
        help=(
            f"Number of random HEALPix level-8 pixels (default {DEFAULT_N_PIXELS}; "
            f"1% sky = {ONE_PERCENT_N_PIXELS}; fraction = n / 786432). "
            "Published handbook figures stay on the default until regenerated."
        ),
    )
    parser.add_argument(
        "--pixels-per-query",
        type=int,
        default=DEFAULT_PIXELS_PER_QUERY,
        help="Pixels per TAP quest (keeps quests under the 60 s TAP limit)",
    )
    parser.add_argument(
        "--max-new-chunks",
        type=int,
        default=None,
        help="Download at most N new chunks this run (resume-friendly)",
    )
    parser.add_argument(
        "--assemble-only",
        action="store_true",
        help="Skip TAP; assemble Parquet + manifest from cached chunks only",
    )
    parser.add_argument(
        "--parallax-over-error-min",
        type=float,
        default=DEFAULT_PARALLAX_OVER_ERROR_MIN,
    )
    parser.add_argument(
        "--colour-error-max",
        type=float,
        default=DEFAULT_COLOUR_ERROR_MAX,
    )
    parser.add_argument(
        "--count-only",
        action="store_true",
        help="Run COUNT(*) calibration query only; do not download",
    )
    parser.add_argument(
        "--print-adql",
        action="store_true",
        help="Print one quest ADQL template and exit",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="List cached chunks and exit",
    )
    args = parser.parse_args(argv)

    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:  # noqa: BLE001
        pass

    paths = analysis_paths(args.analysis_id, require=("data",), ensure_cache=True)
    config = SampleConfig(
        n_pixels=args.n_pixels,
        pixels_per_query=args.pixels_per_query,
        parallax_over_error_min=args.parallax_over_error_min,
        colour_error_max=args.colour_error_max,
    )
    chunks_dir = paths.chunks_dir

    if args.print_adql:
        print(build_sample_adql(config))
        return 0

    if args.status:
        cached = list_cached_chunks(chunks_dir)
        print(f"chunks_dir={chunks_dir}")
        print(f"n_cached={len(cached)}")
        for path in cached:
            print(f"  {path.name}")
        return 0

    if args.count_only:
        print(build_count_adql(config), file=sys.stderr)
        result = run_adql(build_count_adql(config), verbose=True, prefer_sync=False)
        n = int(result["n"].iloc[0])
        print(f"filtered_rows={n}")
        return 0

    frame = fetch_sample(
        paths.sample_parquet_path,
        config=config,
        manifest_path=paths.manifest_path,
        verbose=True,
        max_new_chunks=args.max_new_chunks,
        assemble_only=args.assemble_only,
    )
    print(f"sample_rows={len(frame)}")
    print(f"parquet={paths.sample_parquet_path}")
    print(f"manifest={paths.manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
