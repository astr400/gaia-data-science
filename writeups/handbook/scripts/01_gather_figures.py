#!/usr/bin/env python3
"""Copy key figures from analysis img/ folders into writeups/handbook/figures/."""

from __future__ import annotations

import json
import shutil

from gaia_common.paths import course_figures_dir, repo_root

FIGURES: tuple[tuple[str, str, str], ...] = (
    ("01-poc-hr-diagram", "cmd_density.png", "poc_cmd_density.png"),
    ("01-poc-hr-diagram", "sky_footprint.png", "poc_sky_footprint.png"),
    ("02-02-cmd-selection-bias", "cmd_cut_stacks.png", "selection_cut_stacks.png"),
    ("03-volume-limited-cmd", "cmd_volume_vs_poc.png", "volume_vs_poc.png"),
    ("03-volume-limited-cmd", "cmd_volume_blended.png", "volume_blended.png"),
    ("03-volume-limited-cmd", "mg_lf_estimators.png", "volume_mg_lf_estimators.png"),
    ("04-cmd-population-clusters", "cmd_known_sequences.png", "clusters_known_sequences.png"),
    ("04-cmd-population-clusters", "cmd_residual.png", "clusters_residual.png"),
    ("05-ruwe-binary-cmd", "cmd_ruwe_split.png", "ruwe_split.png"),
    ("05-ruwe-binary-cmd", "cmd_ruwe_overlay.png", "ruwe_overlay.png"),
    ("05-ruwe-binary-cmd", "cmd_hard_vs_soft_binary.png", "ruwe_hard_vs_soft.png"),
    ("06-extinction-sightlines", "cmd_plane_vs_pole.png", "extinction_plane_vs_pole.png"),
    ("06-extinction-sightlines", "colour_hist_plane_vs_pole.png", "extinction_colour_hist.png"),
    ("07-open-cluster-cmd", "cmd_pleiades_isochrones.png", "pleiades_isochrones.png"),
    ("07-open-cluster-cmd", "cmd_field_isochrone_contrast.png", "field_isochrone_contrast.png"),
    ("08-01-local-wd-sequence", "cmd_local_wd_highlight.png", "wd_local_highlight.png"),
    ("08-01-local-wd-sequence", "cmd_wd_zoom.png", "wd_zoom.png"),
    ("08-02-moving-groups-kinematics", "pm_plane.png", "kinematics_pm_plane.png"),
    ("08-02-moving-groups-kinematics", "clump_sky_cmd.png", "kinematics_clump_sky_cmd.png"),
    ("08-03-young-association-cmd", "cmd_upper_sco.png", "young_upper_sco.png"),
    ("08-03-young-association-cmd", "pm_window_vs_hdbscan.png", "young_window_vs_hdbscan.png"),
    ("09-01-pulsators-cmd", "cmd_pulsators_pl.png", "pulsators_cmd_pl.png"),
    ("09-02-nss-orbits-cmd", "cmd_nss_vs_ruwe.png", "nss_vs_ruwe.png"),
    ("09-02-nss-orbits-cmd", "nss_period_hist.png", "nss_period_hist.png"),
    ("10-01-extinction-corrected-cmd", "cmd_obs_vs_corrected.png", "extcorr_cmd.png"),
    ("10-01-extinction-corrected-cmd", "extinction_params_hist.png", "extcorr_hists.png"),
    ("11-01-ap-xp-teaser", "cmd_teff_kiel.png", "apxp_teff_kiel.png"),
    ("11-01-ap-xp-teaser", "cmd_mh.png", "apxp_mh_cmd.png"),
    ("11-01-ap-xp-teaser", "distance_parallax_vs_gspphot.png", "apxp_dist_compare.png"),
    ("12-01-ap-rvs-gspspec", "cmd_mh_kiel_alpha.png", "gspspec_cmd_kiel.png"),
    ("12-01-ap-rvs-gspspec", "mh_phot_vs_spec.png", "gspspec_mh_compare.png"),
    ("12-01-ap-rvs-gspspec", "teff_phot_vs_spec.png", "gspspec_teff_compare.png"),
    ("12-01-ap-rvs-gspspec", "cmd_clean_vs_reject.png", "gspspec_clean_vs_reject.png"),
    ("13-01-ap-chem-abundances", "cmd_mgfe_mh.png", "apchem_cmd_mgfe.png"),
    ("13-01-ap-chem-abundances", "mgfe_vs_alphafe.png", "apchem_mg_vs_alpha.png"),
    ("13-01-ap-chem-abundances", "cafe_vs_mgfe.png", "apchem_ca_vs_mg.png"),
    ("14-01-tge-vs-stellar-extinction", "sky_a0_tge_vs_star.png", "tge_sky_a0.png"),
    ("14-01-tge-vs-stellar-extinction", "a0_star_vs_tge.png", "tge_a0_compare.png"),
    ("14-01-tge-vs-stellar-extinction", "a0_residual_vs_b.png", "tge_a0_residual_b.png"),
    ("14-01-tge-vs-stellar-extinction", "sfd_vs_gaia_a0.png", "tge_sfd_vs_gaia.png"),
    ("15-01-variability-census", "cmd_variability_classes.png", "varicensus_cmd.png"),
    ("15-01-variability-census", "variability_abs_b_by_class.png", "varicensus_b.png"),
    ("15-01-variability-census", "period_luminosity_classes.png", "varicensus_pl.png"),
    ("16-01-nss-solution-census", "cmd_nss_solution_types.png", "nsscensus_cmd.png"),
    ("16-01-nss-solution-census", "nss_period_by_type.png", "nsscensus_period.png"),
    ("16-01-nss-solution-census", "nss_ruwe_fraction_by_type.png", "nsscensus_ruwe.png"),
    ("16-01-nss-solution-census", "nss_capped_vs_abundance.png", "nsscensus_abundance.png"),
    ("17-01-ap-chem-multi-element", "chem_planes_mg_si_ni.png", "chemelem_planes.png"),
    ("17-01-ap-chem-multi-element", "sife_vs_mgfe.png", "chemelem_si_vs_mg.png"),
    ("17-01-ap-chem-multi-element", "nife_vs_mgfe.png", "chemelem_ni_vs_mg.png"),
    ("17-01-ap-chem-multi-element", "cmd_si_ni.png", "chemelem_cmd_si_ni.png"),
    # Promoted 20-* / 21-* exploration panels
    ("20-01-field-evolutionary-ridges", "ridge_block_jackknife.png", "sequences_ridge_jackknife.png"),
    ("20-01-field-evolutionary-ridges", "cmd_ridges_1pct.png", "sequences_ridges_1pct.png"),
    ("20-03-wd-cooling-structure", "cmd_wd_cooling_density.png", "wd_cooling_density.png"),
    ("20-05-unseen-compact-companions", "cmd_companion_candidates.png", "nss_companion_candidates.png"),
    ("20-05-unseen-compact-companions", "candidate_type_counts.png", "nss_candidate_counts.png"),
    ("24-01-mdwarf-gap", "mdwarf_gap.png", "sequences_mdwarf_gap.png"),
    ("24-03-halo-sequences", "halo_sequences.png", "sequences_halo.png"),
    ("21-02-abl-pulsator-pl", "pl_hard_vs_abl.png", "pulsators_hard_vs_abl.png"),
    ("21-03-5d-membership-bridge", "n_vs_min_cluster_size.png", "clusters_n_vs_mcs.png"),
    ("21-03-5d-membership-bridge", "cmd_window_vs_hdbscan.png", "clusters_window_vs_hdbscan.png"),
    ("21-04-moving-groups-readiness", "pm_window_vs_hdbscan.png", "kinematics_window_vs_hdbscan.png"),
    ("21-04-moving-groups-readiness", "clump_sky_cmd.png", "kinematics_hdbscan_sky_cmd.png"),
    ("21-05-design-weighted-densities", "lf_raw_vs_weighted.png", "volume_lf_raw_vs_weighted.png"),
)


def main() -> None:
    root = repo_root()
    dest_dir = course_figures_dir(root)
    dest_dir.mkdir(parents=True, exist_ok=True)

    copied: list[str] = []
    missing: list[str] = []
    for analysis_id, src_name, dest_name in FIGURES:
        src = root / "analyses" / analysis_id / "img" / src_name
        if not src.is_file():
            missing.append(f"{analysis_id}/img/{src_name}")
            continue
        shutil.copy2(src, dest_dir / dest_name)
        copied.append(dest_name)

    (dest_dir / "export_meta.json").write_text(json.dumps({"copied": copied, "missing": missing}, indent=2) + "\n")
    print(f"Copied {len(copied)} figures → {dest_dir}")
    if missing:
        print("Missing:", ", ".join(missing))


if __name__ == "__main__":
    main()
