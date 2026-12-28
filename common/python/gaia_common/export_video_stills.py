#!/usr/bin/env python3
"""Export handbook-quality stills for educational video packets.

Copies existing ``analyses/<id>/img/*.png`` into ``exports/video_stills/<packet>/``
with ``scene_card.json`` per the video-stills contract. Does not replot science
or assemble Google Vids / Manim / TTS.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from gaia_common.paths import analysis_paths, repo_root, video_stills_dir


@dataclass(frozen=True)
class SceneSpec:
    role: str
    analysis_id: str
    src_png: str
    n: int
    title: str
    subtitle: str
    narration_hook: str
    n_note: str | None = None
    handbook_dest: str | None = None
    required: bool = True
    still_kind: str = "cmd_hexbin"  # cmd_hexbin | sky | histogram | kiel | scatter


@dataclass(frozen=True)
class PacketSpec:
    packet_id: str
    title: str
    handbook_sections: tuple[str, ...]
    handbook_paths: tuple[str, ...]
    analysis_ids: tuple[str, ...]
    do_not_claim: tuple[str, ...]
    scenes: tuple[SceneSpec, ...]
    notes: str = ""


_DUST_CLAIMS = (
    "No full external 3D dust cube as the Sample Card product.",
    "Do not equate pipeline A_G with a pure foreground screen.",
    "Do not invent TAP/ADQL narration.",
    "Prefer concordance N over mismatched Key-findings counts for captions.",
)

_CLUSTER_CLAIMS = (
    "Do not claim Galaxy-wide star-formation rates from one association.",
    "Do not treat didactic isochrones as fitted Bayesian ages for the field.",
    "Do not narrate TAP job status or ADQL.",
    "Line-of-sight depth and patchy dust remain entangled with age for Upper Sco.",
)

_RUWE_CLAIMS = (
    "RUWE is not mass ratio q.",
    "Do not claim a complete binary fraction for the Galaxy from this parent.",
    "Do not equate every above-MS excess star with an NSS orbital solution.",
    "Prefer concordance / plotted N for NSS census captions when prose N is larger.",
    "No TAP/ADQL narration.",
)

_MULTISCALE_CLAIMS = (
    "Representative HEALPix draw is not a complete luminosity function.",
    "Do not narrate the stale ~270k POC random_index parent as the handbook Sample Card.",
    "No TAP/ADQL on screen.",
)

_WD_CLAIMS = (
    "Do not claim DA/DB or Q-branch demographics at this N.",
    "Do not treat the photometric box as a complete Galactic WD luminosity function.",
    "No TAP/ADQL narration.",
)

_VARIABLES_CLAIMS = (
    "Quotas are archive caps, not Galactic abundances or occurrence rates.",
    "Do not claim a complete variability census of Gaia DR4.",
    "No TAP/ADQL narration.",
    "Latitude is a population tag, not a classifier shortcut that replaces photometry.",
)

_MOVING_GROUP_CLAIMS = (
    "Do not equate a PM/parallax window with a uniquely defined bound cluster.",
    "Do not claim complete membership or ages for the Hyades from this didactic window.",
    "No TAP/ADQL narration.",
)

_PIPELINES_CLAIMS = (
    "Flag cuts are MNAR — do not treat clean Spec as a representative metallicity census.",
    "Do not claim Galaxy-wide [α/Fe] demographics from N~300.",
    "Kiel diagrams are not dynamical masses.",
    "No TAP/ADQL narration.",
)

VIDEO_PACKETS: dict[str, PacketSpec] = {
    "dust_before_correction": PacketSpec(
        packet_id="dust_before_correction",
        title="Dust before the correction",
        handbook_sections=("3.1", "4.1", "4.4"),
        handbook_paths=(
            "writeups/handbook/ch31_dust.tex",
            "writeups/handbook/ch41_extcorr.tex",
            "writeups/handbook/ch44_map_vs_stellar.tex",
        ),
        analysis_ids=(
            "06-extinction-sightlines",
            "10-01-extinction-corrected-cmd",
            "14-01-tge-vs-stellar-extinction",
        ),
        do_not_claim=_DUST_CLAIMS,
        scenes=(
            SceneSpec(
                role="plane_vs_pole",
                analysis_id="06-extinction-sightlines",
                src_png="cmd_plane_vs_pole.png",
                handbook_dest="extinction_plane_vs_pole.png",
                n=96100,
                n_note="Concordance plotted N for |b|<10° panel; companion pole N=13713",
                title="Plane vs pole",
                subtitle="Mid-plane sightlines look redder",
                narration_hook=(
                    "Before any per-star correction, mid-plane sightlines look redder "
                    "and more dispersed than the poles."
                ),
            ),
            SceneSpec(
                role="colour_hist",
                analysis_id="06-extinction-sightlines",
                src_png="colour_hist_plane_vs_pole.png",
                handbook_dest="extinction_colour_hist.png",
                n=96100,
                n_note="Plane N=96100; pole N=13713",
                title="Colour histogram",
                subtitle="Latitude split in colour",
                narration_hook=(
                    "The same latitude split shows up in the colour distribution — "
                    "selection of sightline, not a new stellar class."
                ),
                still_kind="histogram",
            ),
            SceneSpec(
                role="obs_vs_corrected",
                analysis_id="10-01-extinction-corrected-cmd",
                src_png="cmd_obs_vs_corrected.png",
                handbook_dest="extcorr_cmd.png",
                n=1216615,
                title="Observed vs A_G-corrected CMD",
                subtitle="Pipeline extinction can sharpen ridges",
                narration_hook=(
                    "Catalogue A_G can tighten CMD ridges, but those columns are "
                    "joint with other stellar parameters."
                ),
            ),
            SceneSpec(
                role="extinction_params",
                analysis_id="10-01-extinction-corrected-cmd",
                src_png="extinction_params_hist.png",
                handbook_dest="extcorr_hists.png",
                n=1216615,
                title="Extinction parameter histograms",
                subtitle="Requiring extinction is a selection",
                narration_hook=(
                    "Requiring extinction columns is itself a selection on who appears."
                ),
                still_kind="histogram",
            ),
            SceneSpec(
                role="tge_sky",
                analysis_id="14-01-tge-vs-stellar-extinction",
                src_png="sky_a0_tge_vs_star.png",
                handbook_dest="tge_sky_a0.png",
                n=65000,
                title="TGE sky A_0",
                subtitle="Total column is not foreground to one star",
                narration_hook=(
                    "Total-column maps (TGE) integrate through the Galaxy; they are "
                    "not automatically the extinction in front of one star."
                ),
                still_kind="sky",
            ),
            SceneSpec(
                role="a0_compare",
                analysis_id="14-01-tge-vs-stellar-extinction",
                src_png="a0_star_vs_tge.png",
                handbook_dest="tge_a0_compare.png",
                n=65000,
                title="Star vs TGE A_0",
                subtitle="Disk stars vs total-column prior",
                narration_hook=(
                    "Stars inside the disk should not claim more extinction than a "
                    "sensible total-column prior without a new model."
                ),
                still_kind="scatter",
            ),
            SceneSpec(
                role="sfd_vs_gaia",
                analysis_id="14-01-tge-vs-stellar-extinction",
                src_png="sfd_vs_gaia_a0.png",
                handbook_dest="tge_sfd_vs_gaia.png",
                n=65000,
                title="SFD vs Gaia A_0",
                subtitle="External maps correlate — still not a 3D cube",
                narration_hook=(
                    "External maps (e.g. SFD) correlate with Gaia extinction products "
                    "— still not a free 3D dust cube for this packet."
                ),
                still_kind="scatter",
            ),
        ),
    ),
    "cluster_not_field": PacketSpec(
        packet_id="cluster_not_field",
        title="One cluster is not the field",
        handbook_sections=("3.2", "3.4"),
        handbook_paths=(
            "writeups/handbook/ch32_clusters.tex",
            "writeups/handbook/ch34_young.tex",
        ),
        analysis_ids=(
            "07-open-cluster-cmd",
            "08-03-young-association-cmd",
            "21-03-5d-membership-bridge",
        ),
        do_not_claim=_CLUSTER_CLAIMS,
        scenes=(
            SceneSpec(
                role="pleiades",
                analysis_id="07-open-cluster-cmd",
                src_png="cmd_pleiades_isochrones.png",
                handbook_dest="pleiades_isochrones.png",
                n=1097,
                n_note="Pleiades members after cone + kinematics keep",
                title="Pleiades + isochrones",
                subtitle="Coeval sequence with didactic tracks",
                narration_hook=(
                    "A narrow Pleiades window keeps a tight coeval sequence that "
                    "didactic young tracks can describe — including a parallel binary sequence."
                ),
            ),
            SceneSpec(
                role="field_contrast",
                analysis_id="07-open-cluster-cmd",
                src_png="cmd_field_isochrone_contrast.png",
                handbook_dest="field_isochrone_contrast.png",
                n=273042,
                n_note="Volume parent N=273042",
                title="Same tracks on the field",
                subtitle="Cluster tracks miss the messy field CMD",
                narration_hook=(
                    "Drop those same tracks on the local field volume and they miss "
                    "the messy field CMD."
                ),
            ),
            SceneSpec(
                role="upper_sco",
                analysis_id="08-03-young-association-cmd",
                src_png="cmd_upper_sco.png",
                handbook_dest="young_upper_sco.png",
                n=3010,
                n_note="Upper Sco members 3010; above-MS excess 1304",
                title="Upper Sco above field MS",
                subtitle="Pre-main-sequence excess",
                narration_hook=(
                    "Pre-main-sequence members in Upper Sco sit above the field main "
                    "sequence — age and dust still entangle."
                ),
            ),
            SceneSpec(
                role="young_window_hdbscan",
                analysis_id="08-03-young-association-cmd",
                src_png="pm_window_vs_hdbscan.png",
                handbook_dest="young_window_vs_hdbscan.png",
                n=3010,
                title="Window vs HDBSCAN",
                subtitle="Membership rule is not unique",
                narration_hook=(
                    "A proper-motion / parallax window is not the same as an unsupervised "
                    "5D membership run."
                ),
            ),
            SceneSpec(
                role="n_vs_mcs",
                analysis_id="21-03-5d-membership-bridge",
                src_png="n_vs_min_cluster_size.png",
                handbook_dest="clusters_n_vs_mcs.png",
                n=1101,
                n_note="HDBSCAN N vs min_cluster_size spreads 1101 / 2232",
                title="Membership N vs min_cluster_size",
                subtitle="Count moves with the clustering rule",
                narration_hook=(
                    "Change min_cluster_size and the membership count moves — the Sample "
                    "Card must state the rule."
                ),
                still_kind="scatter",
            ),
            SceneSpec(
                role="cmd_window_hdbscan",
                analysis_id="21-03-5d-membership-bridge",
                src_png="cmd_window_vs_hdbscan.png",
                handbook_dest="clusters_window_vs_hdbscan.png",
                n=1101,
                n_note="Spreads 1101 / 2232 depending on rule",
                title="Window vs 5D HDBSCAN CMDs",
                subtitle="Selection story defines the cluster",
                narration_hook=(
                    "Side-by-side CMDs show how “the cluster” depends on the selection "
                    "story, not on a unique star list from the sky alone."
                ),
            ),
        ),
    ),
    "ruwe_not_orbit": PacketSpec(
        packet_id="ruwe_not_orbit",
        title="RUWE is not an orbit",
        handbook_sections=("2.2", "5.3"),
        handbook_paths=(
            "writeups/handbook/ch22_binaries.tex",
            "writeups/handbook/ch53_nss_overlap.tex",
        ),
        analysis_ids=(
            "05-ruwe-binary-cmd",
            "09-02-nss-orbits-cmd",
            "16-01-nss-solution-census",
        ),
        do_not_claim=_RUWE_CLAIMS,
        scenes=(
            SceneSpec(
                role="ruwe_split",
                analysis_id="05-ruwe-binary-cmd",
                src_png="cmd_ruwe_split.png",
                handbook_dest="ruwe_split.png",
                n=5675,
                title="RUWE split CMD",
                subtitle="Above-MS cloud as binary/blend proxy",
                narration_hook=(
                    "Splitting on RUWE highlights an above-main-sequence cloud — a binary "
                    "or blend proxy, not a new luminosity class."
                ),
            ),
            SceneSpec(
                role="ruwe_overlay",
                analysis_id="05-ruwe-binary-cmd",
                src_png="cmd_ruwe_overlay.png",
                handbook_dest="ruwe_overlay.png",
                n=5675,
                title="High-RUWE overlay",
                subtitle="Where unresolved pairs prefer to sit",
                narration_hook=(
                    "Overlaying high-RUWE on the field density shows where unresolved "
                    "pairs prefer to sit."
                ),
            ),
            SceneSpec(
                role="hard_vs_soft",
                analysis_id="05-ruwe-binary-cmd",
                src_png="cmd_hard_vs_soft_binary.png",
                handbook_dest="ruwe_hard_vs_soft.png",
                n=84824,
                n_note="Hard box N=84824; soft N=52007",
                title="Hard vs soft binary box",
                subtitle="State which rule you used",
                narration_hook=(
                    "A hard RUWE-or-ridge box is not the same as a soft probabilistic "
                    "binary model — state which rule you used."
                ),
            ),
            SceneSpec(
                role="nss_vs_ruwe",
                analysis_id="09-02-nss-orbits-cmd",
                src_png="cmd_nss_vs_ruwe.png",
                handbook_dest="nss_vs_ruwe.png",
                n=7000,
                n_note="Follow figure-map row for this panel (~7k; not full census prose N)",
                title="NSS vs RUWE",
                subtitle="Incomplete overlap of channels",
                narration_hook=(
                    "Cross-matching NSS orbits against RUWE shows incomplete overlap: "
                    "orbits and RUWE answer different questions."
                ),
            ),
            SceneSpec(
                role="nss_period_hist",
                analysis_id="09-02-nss-orbits-cmd",
                src_png="nss_period_hist.png",
                handbook_dest="nss_period_hist.png",
                n=7000,
                title="NSS period histogram",
                subtitle="Periods span orders of magnitude",
                narration_hook=(
                    "Orbital periods span orders of magnitude; solution type matters."
                ),
                still_kind="histogram",
            ),
            SceneSpec(
                role="nss_solution_types",
                analysis_id="16-01-nss-solution-census",
                src_png="cmd_nss_solution_types.png",
                handbook_dest="nsscensus_cmd.png",
                n=15492,
                n_note="Plotted concordance ~15492 for §5.3 census panels (not prose 38973)",
                title="NSS solution-type CMD",
                subtitle="Types occupy different CMD loci",
                narration_hook=(
                    "Different nss_two_body_orbit solution types occupy different CMD loci."
                ),
            ),
            SceneSpec(
                role="nss_period_by_type",
                analysis_id="16-01-nss-solution-census",
                src_png="nss_period_by_type.png",
                handbook_dest="nsscensus_period.png",
                n=15492,
                title="Period by solution type",
                subtitle="Families separate in period",
                narration_hook=(
                    "Period distributions separate eclipsing, spectroscopic, and "
                    "astrometric families."
                ),
                still_kind="histogram",
            ),
            SceneSpec(
                role="nss_ruwe_by_type",
                analysis_id="16-01-nss-solution-census",
                src_png="nss_ruwe_fraction_by_type.png",
                handbook_dest="nsscensus_ruwe.png",
                n=15492,
                title="RUWE fraction by type",
                subtitle="Inflation is not universal",
                narration_hook=(
                    "RUWE inflation is not universal across solution types — "
                    "AstroSpectroSB1 may lack single-star RUWE by construction; eclipsing "
                    "binaries need not look high-RUWE."
                ),
                still_kind="histogram",
            ),
        ),
    ),
    "gaia_multiscale": PacketSpec(
        packet_id="gaia_multiscale",
        title="Gaia multiscale (handbook stills bridge)",
        handbook_sections=("1.1", "1.2", "1.3", "1.4", "2.3"),
        handbook_paths=(
            "writeups/handbook/ch11_parent_sample.tex",
            "writeups/handbook/ch12_astrometric_quality.tex",
            "writeups/handbook/ch13_photometric_quality.tex",
            "writeups/handbook/ch14_clean_cmd.tex",
            "writeups/handbook/ch23_volume_bias.tex",
        ),
        analysis_ids=(
            "01-poc-hr-diagram",
            "02-02-cmd-selection-bias",
            "03-volume-limited-cmd",
        ),
        do_not_claim=_MULTISCALE_CLAIMS,
        notes="Minimum bridge: sky, field CMD, cut stacks, volume vs field. Optional scenes skip if PNG missing.",
        scenes=(
            SceneSpec(
                role="sky_footprint",
                analysis_id="01-poc-hr-diagram",
                src_png="sky_footprint.png",
                handbook_dest="poc_sky_footprint.png",
                n=1220183,
                title="Sky footprint",
                subtitle="HEALPix 1% cluster draw",
                narration_hook=(
                    "The HEALPix 1% sky footprint is a stated cluster draw — residual "
                    "structure is sampling design."
                ),
                still_kind="sky",
            ),
            SceneSpec(
                role="cmd_density",
                analysis_id="01-poc-hr-diagram",
                src_png="cmd_density.png",
                handbook_dest="poc_cmd_density.png",
                n=1220183,
                title="Field CMD density",
                subtitle="Baseline observational HR diagram",
                narration_hook=(
                    "The baseline field CMD is the observational HR diagram after quality floors."
                ),
            ),
            SceneSpec(
                role="threshold_eda",
                analysis_id="01-poc-hr-diagram",
                src_png="cmd_threshold_eda.png",
                handbook_dest="poc_cmd_threshold_eda.png",
                n=1220183,
                title="Threshold EDA",
                subtitle="Ridges persist while selection reveals structure",
                narration_hook=(
                    "Threshold EDA shows ridges persist while selection reveals structure."
                ),
                required=False,
            ),
            SceneSpec(
                role="cut_stacks",
                analysis_id="02-02-cmd-selection-bias",
                src_png="cmd_cut_stacks.png",
                handbook_dest="selection_cut_stacks.png",
                n=1220183,
                n_note="Loose / baseline / strict stacks: 1261049 / 1220183 / 609149",
                title="Cut stacks",
                subtitle="Tightening floors removes faint dwarfs and giants first",
                narration_hook=(
                    "Tightening colour-error and parallax S/N removes faint dwarfs and "
                    "distant giants first."
                ),
            ),
            SceneSpec(
                role="volume_vs_poc",
                analysis_id="03-volume-limited-cmd",
                src_png="cmd_volume_vs_poc.png",
                handbook_dest="volume_vs_poc.png",
                n=273042,
                n_note="Volume 273042 vs field 1220183",
                title="Volume vs field CMD",
                subtitle="Different Sample Card than a parallax floor",
                narration_hook=(
                    "A complete d<100 pc sphere is a different Sample Card than a parallax "
                    "floor on the field draw."
                ),
            ),
            SceneSpec(
                role="volume_blended",
                analysis_id="03-volume-limited-cmd",
                src_png="cmd_volume_blended.png",
                handbook_dest="volume_blended.png",
                n=265154,
                n_note="Clean 265154 after removing 7888 blended",
                title="Volume blended hygiene",
                subtitle="Blend flags change who remains",
                narration_hook="Blend hygiene changes who remains in the volume CMD.",
                required=False,
            ),
            SceneSpec(
                role="mg_lf_estimators",
                analysis_id="03-volume-limited-cmd",
                src_png="mg_lf_estimators.png",
                handbook_dest="volume_mg_lf_estimators.png",
                n=273042,
                title="M_G LF estimators",
                subtitle="Volume vs magnitude-limited disagree",
                narration_hook=(
                    "Volume versus magnitude-limited M_G histograms disagree strongly "
                    "(design vs estimator)."
                ),
                required=False,
                still_kind="histogram",
            ),
        ),
    ),
    "local_wd_sequence": PacketSpec(
        packet_id="local_wd_sequence",
        title="Local white-dwarf sequence",
        handbook_sections=("3.3",),
        handbook_paths=("writeups/handbook/ch33_white_dwarfs.tex",),
        analysis_ids=(
            "08-01-local-wd-sequence",
            "20-03-wd-cooling-structure",
            "22-02-40eri-wd-mass-radius",
        ),
        do_not_claim=_WD_CLAIMS,
        scenes=(
            SceneSpec(
                role="wd_highlight",
                analysis_id="08-01-local-wd-sequence",
                src_png="cmd_local_wd_highlight.png",
                handbook_dest="wd_local_highlight.png",
                n=10877,
                n_note="WD photometric box N=10877 on volume parent 273042",
                title="WD highlight on volume CMD",
                subtitle="Photometric box far below the MS",
                narration_hook=(
                    "On the complete 100 pc sphere, a photometric box isolates a "
                    "white-dwarf sequence far below the main sequence."
                ),
            ),
            SceneSpec(
                role="wd_zoom",
                analysis_id="08-01-local-wd-sequence",
                src_png="cmd_wd_zoom.png",
                handbook_dest="wd_zoom.png",
                n=10877,
                title="WD sequence zoom",
                subtitle="Cooling track in absolute magnitude and colour",
                narration_hook=(
                    "Zooming shows a cooling track — absolute magnitude and colour "
                    "organise the local WDs."
                ),
            ),
            SceneSpec(
                role="wd_cooling_density",
                analysis_id="20-03-wd-cooling-structure",
                src_png="cmd_wd_cooling_density.png",
                handbook_dest="wd_cooling_density.png",
                n=10877,
                n_note="Cooling IQR ≈ 0.46 mag (not a DA/DB split)",
                title="Cooling density + IQR",
                subtitle="Measured width along the sequence",
                narration_hook=(
                    "Density along the sequence has a measured width (IQR); that is not "
                    "a spectral-type census."
                ),
            ),
            SceneSpec(
                role="40eri_components",
                analysis_id="22-02-40eri-wd-mass-radius",
                src_png="cmd_40eri_components.png",
                n=3,
                n_note="Named system exemplar; exploration still",
                title="40 Eri components",
                subtitle="Resolved system on the local sequence",
                narration_hook=(
                    "One resolved system (40 Eri) anchors the sequence without claiming "
                    "a full mass–radius relation for the sample."
                ),
                required=False,
            ),
        ),
    ),
    "variables_have_latitude": PacketSpec(
        packet_id="variables_have_latitude",
        title="Variables have a latitude",
        handbook_sections=("5.1", "5.2"),
        handbook_paths=(
            "writeups/handbook/ch51_variability.tex",
            "writeups/handbook/ch52_pulsators.tex",
        ),
        analysis_ids=(
            "15-01-variability-census",
            "09-01-pulsators-cmd",
            "21-02-abl-pulsator-pl",
        ),
        do_not_claim=_VARIABLES_CLAIMS,
        scenes=(
            SceneSpec(
                role="variability_cmd",
                analysis_id="15-01-variability-census",
                src_png="cmd_variability_classes.png",
                handbook_dest="varicensus_cmd.png",
                n=6037,
                n_note="Archive quotas (caps): Cepheid 725, RR 3692, EB ~6037, YSO ~1804, flaring ~2951",
                title="Variability classes on CMD",
                subtitle="Families occupy different CMD loci",
                narration_hook=(
                    "Different variability families occupy different CMD loci against "
                    "the field backdrop."
                ),
            ),
            SceneSpec(
                role="abs_b_by_class",
                analysis_id="15-01-variability-census",
                src_png="variability_abs_b_by_class.png",
                handbook_dest="varicensus_b.png",
                n=6037,
                title="|b| by family",
                subtitle="Median absolute latitude as a population tag",
                narration_hook=(
                    "Median absolute latitude tags populations — Cepheids hug the plane; "
                    "flaring dwarfs look more isotropic."
                ),
                still_kind="histogram",
            ),
            SceneSpec(
                role="period_luminosity",
                analysis_id="15-01-variability-census",
                src_png="period_luminosity_classes.png",
                handbook_dest="varicensus_pl.png",
                n=6037,
                title="Period–luminosity classes",
                subtitle="Structure without a complete census",
                narration_hook=(
                    "Period–luminosity structure separates classes without claiming a "
                    "complete census."
                ),
                still_kind="scatter",
            ),
            SceneSpec(
                role="pulsators_pl",
                analysis_id="09-01-pulsators-cmd",
                src_png="cmd_pulsators_pl.png",
                handbook_dest="pulsators_cmd_pl.png",
                n=4417,
                n_note="Cepheid 725 + RR Lyrae 3692 archive caps",
                title="Cepheid / RR Lyrae CMD+P–L",
                subtitle="Classes separate on CMD and in M_G–log P",
                narration_hook=(
                    "Cepheids and RR Lyrae separate cleanly on the CMD and in M_G–log P."
                ),
            ),
            SceneSpec(
                role="hard_vs_abl",
                analysis_id="21-02-abl-pulsator-pl",
                src_png="pl_hard_vs_abl.png",
                handbook_dest="pulsators_hard_vs_abl.png",
                n=725,
                title="Hard vs ABL P–L",
                subtitle="State which estimator",
                narration_hook=(
                    "A Wesenheit or ABL view can tighten the Cepheid sequence by handling "
                    "extinction / parallax differently — state which estimator."
                ),
                still_kind="scatter",
            ),
        ),
    ),
    "moving_group_window": PacketSpec(
        packet_id="moving_group_window",
        title="A moving group is a window",
        handbook_sections=("3.5",),
        handbook_paths=("writeups/handbook/ch35_moving_groups.tex",),
        analysis_ids=(
            "08-02-moving-groups-kinematics",
            "21-04-moving-groups-readiness",
        ),
        do_not_claim=_MOVING_GROUP_CLAIMS,
        scenes=(
            SceneSpec(
                role="pm_plane",
                analysis_id="08-02-moving-groups-kinematics",
                src_png="pm_plane.png",
                handbook_dest="kinematics_pm_plane.png",
                n=2558,
                n_note="Hyades-like window N=2558",
                title="Local PM plane",
                subtitle="Kinematic clump in proper-motion space",
                narration_hook=(
                    "In local proper-motion space a Hyades-like window picks a kinematic clump."
                ),
                still_kind="scatter",
            ),
            SceneSpec(
                role="window_sky_cmd",
                analysis_id="08-02-moving-groups-kinematics",
                src_png="clump_sky_cmd.png",
                handbook_dest="kinematics_clump_sky_cmd.png",
                n=2558,
                title="Window sky + CMD",
                subtitle="Tighter than a random equal-N draw",
                narration_hook=(
                    "That window’s CMD is tighter than a random equal-N draw from the "
                    "volume — selection, not magic."
                ),
            ),
            SceneSpec(
                role="pm_window_hdbscan",
                analysis_id="21-04-moving-groups-readiness",
                src_png="pm_window_vs_hdbscan.png",
                handbook_dest="kinematics_window_vs_hdbscan.png",
                n=2558,
                n_note="HDBSCAN overlap with window N=285",
                title="Window vs HDBSCAN (PM)",
                subtitle="Lists only partly overlap",
                narration_hook=(
                    "Comparing the window to unsupervised HDBSCAN shows the lists only "
                    "partly overlap."
                ),
                still_kind="scatter",
            ),
            SceneSpec(
                role="hdbscan_sky_cmd",
                analysis_id="21-04-moving-groups-readiness",
                src_png="clump_sky_cmd.png",
                handbook_dest="kinematics_hdbscan_sky_cmd.png",
                n=7976,
                n_note="HDBSCAN clump sky panel ~7976 when listed; caption the plotted panel",
                title="HDBSCAN sky + CMD",
                subtitle="Window ≠ open-cluster core on the sky",
                narration_hook=(
                    "On the sky, the window is not the same as the compact open-cluster "
                    "core — state the rule."
                ),
            ),
        ),
    ),
    "two_pipelines_one_star": PacketSpec(
        packet_id="two_pipelines_one_star",
        title="Two pipelines, one star",
        handbook_sections=("4.2", "4.3"),
        handbook_paths=(
            "writeups/handbook/ch42_phot_vs_spec.tex",
            "writeups/handbook/ch43_rvs_chemistry.tex",
        ),
        analysis_ids=(
            "11-01-ap-xp-teaser",
            "12-01-ap-rvs-gspspec",
            "17-01-ap-chem-multi-element",
        ),
        do_not_claim=_PIPELINES_CLAIMS,
        notes="Requires kiel and scatter stills in addition to CMD panels.",
        scenes=(
            SceneSpec(
                role="teff_kiel",
                analysis_id="11-01-ap-xp-teaser",
                src_png="cmd_teff_kiel.png",
                handbook_dest="apxp_teff_kiel.png",
                n=100000,
                title="GSP-Phot Teff Kiel",
                subtitle="Looks physical — still a pipeline product",
                narration_hook=(
                    "A GSP-Phot Kiel diagram looks like stellar physics — but it is a "
                    "pipeline product on a selected join."
                ),
                still_kind="kiel",
            ),
            SceneSpec(
                role="phot_mh_cmd",
                analysis_id="11-01-ap-xp-teaser",
                src_png="cmd_mh.png",
                handbook_dest="apxp_mh_cmd.png",
                n=100000,
                title="GSP-Phot [M/H] CMD",
                subtitle="Same selected Phot sample",
                narration_hook=(
                    "Colouring by photometric metallicity still sits on the same selected "
                    "Phot sample."
                ),
            ),
            SceneSpec(
                role="mh_phot_vs_spec",
                analysis_id="12-01-ap-rvs-gspspec",
                src_png="mh_phot_vs_spec.png",
                handbook_dest="gspspec_mh_compare.png",
                n=421,
                n_note="Clean one-to-one Phot–Spec panels N=421",
                title="Phot vs Spec [M/H]",
                subtitle="Disagreement off the 1:1 line is the story",
                narration_hook=(
                    "Where Phot and Spec metallicities meet, disagreement off the 1:1 "
                    "line is the story."
                ),
                still_kind="scatter",
            ),
            SceneSpec(
                role="clean_vs_reject",
                analysis_id="12-01-ap-rvs-gspspec",
                src_png="cmd_clean_vs_reject.png",
                handbook_dest="gspspec_clean_vs_reject.png",
                n=8096,
                n_note="Clean Spec 8096 vs rejected 272079",
                title="Clean vs rejected Spec",
                subtitle="Flag cut is MNAR",
                narration_hook=(
                    "A Spec quality-flag cut throws away most rows — MNAR, biased toward "
                    "bright, slow-rotating, metal-rich giants."
                ),
            ),
            SceneSpec(
                role="chem_planes",
                analysis_id="17-01-ap-chem-multi-element",
                src_png="chem_planes_mg_si_ni.png",
                handbook_dest="chemelem_planes.png",
                n=272,
                n_note="Multi-element Mg+Si+Ni N=272 (Si/Ni planes often 316)",
                title="Mg/Si/Ni planes",
                subtitle="Alpha-like behaviour on survivors",
                narration_hook=(
                    "On the tiny clean multi-element sample, Mg and Si track alpha-like "
                    "behaviour versus metallicity."
                ),
                still_kind="scatter",
            ),
            SceneSpec(
                role="si_vs_mg",
                analysis_id="17-01-ap-chem-multi-element",
                src_png="sife_vs_mgfe.png",
                handbook_dest="chemelem_si_vs_mg.png",
                n=316,
                title="Si vs Mg",
                subtitle="Organises survivors without full cartography",
                narration_hook=(
                    "Silicon versus magnesium organises the survivors without claiming a "
                    "full chemical cartography."
                ),
                still_kind="scatter",
            ),
            SceneSpec(
                role="ni_vs_mg",
                analysis_id="17-01-ap-chem-multi-element",
                src_png="nife_vs_mgfe.png",
                handbook_dest="chemelem_ni_vs_mg.png",
                n=316,
                title="Ni vs Mg",
                subtitle="Nickel nearer solar; RVS favours cool giants",
                narration_hook=(
                    "Nickel stays nearer solar; the RVS window still favours cool giants "
                    "— state the selection."
                ),
                still_kind="scatter",
            ),
        ),
    ),
}


def list_packets() -> list[str]:
    return sorted(VIDEO_PACKETS)


def _src_path(analysis_id: str, src_png: str) -> Path:
    return analysis_paths(analysis_id).img_dir / src_png


def _media_name(index: int, role: str) -> str:
    return f"scene_{index:02d}_{role}.png"


def export_packet(packet_id: str, *, root: Path | None = None) -> Path:
    if packet_id not in VIDEO_PACKETS:
        known = ", ".join(list_packets())
        raise SystemExit(f"Unknown packet_id={packet_id!r}. Known: {known}")

    spec = VIDEO_PACKETS[packet_id]
    out_root = video_stills_dir(root) / packet_id
    media_dir = out_root / "media"
    media_dir.mkdir(parents=True, exist_ok=True)

    scenes_out: list[dict] = []
    missing_required: list[str] = []
    skipped_optional: list[str] = []

    for i, scene in enumerate(spec.scenes, start=1):
        src = _src_path(scene.analysis_id, scene.src_png)
        if not src.is_file():
            msg = f"analyses/{scene.analysis_id}/img/{scene.src_png}"
            if scene.required:
                missing_required.append(msg)
            else:
                skipped_optional.append(msg)
            continue

        dest_name = _media_name(i, scene.role)
        dest = media_dir / dest_name
        shutil.copy2(src, dest)

        source: dict[str, str] = {
            "analysis_id": scene.analysis_id,
            "src_png": f"img/{scene.src_png}",
        }
        if scene.handbook_dest:
            source["handbook_dest"] = scene.handbook_dest

        entry: dict = {
            "index": i,
            "title": scene.title,
            "subtitle": scene.subtitle,
            "figure": f"media/{dest_name}",
            "still_kind": scene.still_kind,
            "n": scene.n,
            "narration_hook": scene.narration_hook,
            "do_not_claim": list(spec.do_not_claim),
            "source": source,
        }
        if scene.n_note:
            entry["n_note"] = scene.n_note
        scenes_out.append(entry)

    if missing_required:
        joined = "\n  - ".join(missing_required)
        raise SystemExit(
            f"Missing required source PNGs for {packet_id} "
            f"(run that analysis's existing figure exporter):\n  - {joined}"
        )

    card = {
        "packet_id": spec.packet_id,
        "title": spec.title,
        "handbook_sections": list(spec.handbook_sections),
        "handbook_paths": list(spec.handbook_paths),
        "analysis_ids": list(spec.analysis_ids),
        "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "scenes": scenes_out,
    }
    if skipped_optional:
        card["skipped_optional_sources"] = skipped_optional
    if spec.notes:
        card["notes"] = spec.notes

    (out_root / "scene_card.json").write_text(json.dumps(card, indent=2) + "\n", encoding="utf-8")

    readme = _packet_readme(spec, n_scenes=len(scenes_out), skipped=skipped_optional)
    (out_root / "README.md").write_text(readme, encoding="utf-8")
    return out_root


def _packet_readme(spec: PacketSpec, *, n_scenes: int, skipped: list[str]) -> str:
    sections = ", ".join(f"§{s}" for s in spec.handbook_sections)
    analyses = ", ".join(f"`{a}`" for a in spec.analysis_ids)
    lines = [
        f"# {spec.title}",
        "",
        f"- **packet_id:** `{spec.packet_id}`",
        f"- **Handbook:** {sections}",
        f"- **Analyses:** {analyses}",
        f"- **Scenes exported:** {n_scenes}",
        "",
        "## Regenerate",
        "",
        "```bash",
        f"uv run export-video-stills --packet {spec.packet_id}",
        "```",
        "",
        "Contract: [`reports/video-stills-contract.md`](../../../reports/video-stills-contract.md).",
        "Concordance N follows `writeups/handbook/chC_figure_map.tex` when the PNG is a gathered handbook figure.",
        "",
    ]
    if skipped:
        lines.extend(["## Skipped optional sources", ""])
        for s in skipped:
            lines.append(f"- `{s}`")
        lines.append("")
    if spec.notes:
        lines.extend(["## Notes", "", spec.notes, ""])
    return "\n".join(lines)


def export_all(*, root: Path | None = None) -> list[Path]:
    return [export_packet(pid, root=root) for pid in list_packets()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Copy analysis img/ PNGs into exports/video_stills/<packet>/."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--packet", metavar="ID", help="Export one packet id")
    group.add_argument("--all", action="store_true", help="Export all first-wave packets")
    group.add_argument("--list", action="store_true", help="List packet ids and exit")
    args = parser.parse_args(argv)

    if args.list:
        for pid in list_packets():
            spec = VIDEO_PACKETS[pid]
            n_req = sum(1 for s in spec.scenes if s.required)
            n_opt = sum(1 for s in spec.scenes if not s.required)
            extra = f" (+{n_opt} optional)" if n_opt else ""
            print(f"{pid}\t{spec.title}\t{n_req} scenes{extra}")
        return 0

    root = repo_root()
    if args.all:
        paths = export_all(root=root)
        for p in paths:
            print(f"wrote {p}")
        return 0

    out = export_packet(args.packet, root=root)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
