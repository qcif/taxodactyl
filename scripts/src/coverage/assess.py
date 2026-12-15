"""Assess database coverage of target species at the given locus.

This module features a lot of threading for requests against the Entrez and
GBIF APIs. There can be thousands of requests made in a single run, so a lock
file is used to limit the number of concurrent requests.
"""

import logging
from pprint import pformat

from src.bold.stats import COUNT_RANKS as BOLD_COUNT_RANKS
from src.gbif.maps import draw_occurrence_map, draw_placeholder_map
from src.gbif.relatives import RANK
from src.utils import errors
from src.utils.config import Config
from src.utils import ncbi
from src.utils.flags import FLAGS, Flag

from .fetch import (
    get_related_coverage,
    get_target_coverage,
)
from .targets import fetch_target_taxa, get_targets, get_taxids
from .threads import parallel_process_tasks

logger = logging.getLogger(__name__)
config = Config()

MODULE_NAME = "Database Coverage"
ROOT_TAXON_NOT_ASSESSED_MSG = (
    "Database coverage is not assessed for taxa at kingdom or domain rank"
    " ({target}), because they are too broad for this analysis to be"
    " meaningful."
)
COL_MISSING_MAP_MSG = (
    "Occurrence maps are unavailable for taxa not in the Catalogue of Life."
)


def assess_coverage(query_dir, is_bold) -> dict[str, dict[str, dict]]:
    def get_args(func, query_dir, target, taxid, locus):
        if func == get_target_coverage:
            return func, taxid, target, locus, is_bold
        elif func == get_related_coverage:
            return func, target, locus, query_dir, is_bold

    locus = config.get_locus_for_query(query_dir)
    country = config.get_country_for_query(query_dir, code=True)
    candidate_list, toi_list, pmi = get_targets(query_dir)
    targets = candidate_list + toi_list + [pmi]
    original_targets = {
        'candidate': candidate_list,
        'toi': toi_list,
        'pmi': [pmi],
    }
    if not targets:
        logger.info(
            "Skipping analysis - no target taxon"
            " identified for database coverage assessment."
        )
        return None

    logger.info(
        f"Assessing database coverage for {len(targets)}"
        f" taxon at locus '{locus}' in country '{country}'."
    )
    logger.debug(
        f"collected targets:\n"
        f"  - Candidates: {candidate_list}\n"
        f"  - Taxa of interest: {toi_list}\n"
        f"  - PMI: {pmi}"
    )

    target_records = fetch_target_taxa(targets, query_dir)

    resolved_candidate_list = [
        target_records.original_to_canonical.get(t, t)
        for t in candidate_list
    ]
    resolved_toi_list = [
        target_records.original_to_canonical.get(t, t)
        for t in toi_list
    ]
    resolved_pmi = target_records.original_to_canonical.get(pmi, pmi)

    target_taxids = get_taxids(target_records.all_taxa, query_dir)
    # Targets not in COL, resolved to an NCBI taxid (P5-012)
    ncbi_taxa = {
        name: t for name, t in target_records.col_missing_taxa.items()
        if t.taxid
    }
    ncbi_higher_taxa = {
        name: t for name, t in ncbi_taxa.items()
        if t.is_higher
    }
    ncbi_lower_taxa = {
        name: t for name, t in ncbi_taxa.items()
        if t.genus_record and not t.is_higher
    }
    taxid_to_taxon = {v: k for k, v in target_taxids.items()}
    taxid_to_taxon.update({t.taxid: name for name, t in ncbi_taxa.items()})
    for record, record_og in zip(
        target_records.all_taxa.values(),
        target_records.original_taxa.values(),
    ):
        record.taxid = target_taxids.get(record.canonical_name)
        record_og.taxid = target_taxids.get(record_og.canonical_name)

    logger.debug(
        "Taxids for targets (extracted by taxonkit):\n"
        + pformat(target_taxids, indent=2)
    )

    unknown_taxa = {
        # Extract those for which no taxid was found
        r.canonical_name for r in target_records.all_taxa.values()
        if r.canonical_name not in target_taxids
    }.union({
        # Extract those for which no GBIF record was found
        t for t in targets
        if t not in target_records.root_taxa
        and t not in ncbi_taxa
        and t not in [
            r.taxon
            for r in target_records.all_taxa.values()
        ] + [
            r.taxon
            for r in target_records.original_taxa.values()
        ]
    })

    _draw_occurrence_maps(
        target_records.original_lower_taxa,
        target_records.original_higher_taxa,
        query_dir,
    )
    for name in ncbi_taxa:
        draw_placeholder_map(
            query_dir / config.get_map_filename_for_target(name),
            message=COL_MISSING_MAP_MSG,
        )

    target_canonical_names = [
        r.canonical_name
        for r in target_records.lower_taxa.values()
    ]

    tasks = [
        get_args(
            func,
            query_dir,
            target_records.lower_taxa[target],
            taxid,
            locus,
        )
        for target, taxid in target_taxids.items()
        for func in (
            get_target_coverage,
            get_related_coverage,
        )
        if target in target_canonical_names
    ]

    tasks += [
        (
            get_target_coverage,
            taxid,
            target_records.higher_taxa[target],
            locus,
            is_bold,
        )
        for target, taxid in target_taxids.items()
        if target in target_records.higher_taxa
    ]
    tasks += _ncbi_target_tasks(
        ncbi_taxa, ncbi_lower_taxa, locus, query_dir, is_bold)

    if not (
        len(tasks)
        + len(unknown_taxa)
        + len(target_records.root_taxa)
        + len(ncbi_taxa)
    ):
        raise ValueError(
            "No tasks created for database coverage assessment. This likely"
            " indicates a bug in the code - please report this issue.")

    results, is_error = parallel_process_tasks(
        tasks,
        query_dir,
        {
            **target_taxids,
            **{name: t.taxid for name, t in ncbi_taxa.items()},
        },
        {**target_records.lower_taxa, **ncbi_lower_taxa},
        taxid_to_taxon,
        resolved_candidate_list,
        resolved_toi_list,
        resolved_pmi,
        country,
    )
    for taxon in unknown_taxa:
        for target_type, targets in {
            'candidate': resolved_candidate_list,
            'toi': resolved_toi_list,
            'pmi': [resolved_pmi],
        }.items():
            if taxon in targets:
                results[target_type][taxon] = {
                    'target': None,
                    'related': None,
                    'country': None,
                }
    for taxon in target_records.root_taxa:
        for target_type, targets in original_targets.items():
            if taxon in targets:
                results[target_type][taxon] = {
                    'target': None,
                    'related': None,
                    'country': None,
                    'not_assessed': ROOT_TAXON_NOT_ASSESSED_MSG.format(
                        target=taxon),
                }

    # Rename synonyms back to original target names
    reindexed_results = {
        target_type: {
            taxon: target_data[
                target_records.original_to_canonical.get(taxon, taxon)
            ]
            for taxon in original_targets[target_type]
        }
        for target_type, target_data in results.items()
    }

    _set_flags(
        reindexed_results,
        query_dir,
        {**target_records.original_higher_taxa, **ncbi_higher_taxa},
        root_taxa=target_records.root_taxa,
    )
    results = {
        'coverage': reindexed_results,
        'ncbi_urls': {
            taxon: {
                'blast': ncbi.build_blast_url(
                    target_records.original_taxa[taxon].canonical_name,
                    target_records.original_taxa[taxon].taxid,
                    config,
                ),
                'taxonomy': ncbi.build_taxonomy_url(
                    target_records.original_taxa[taxon].taxid,
                )
            }
            for taxon in target_records.original_taxa
        },
    }
    for taxon, target in ncbi_taxa.items():
        results['ncbi_urls'][taxon] = {
            'blast': ncbi.build_blast_url(taxon, target.taxid, config),
            'taxonomy': ncbi.build_taxonomy_url(target.taxid),
        }
    for taxon in [*unknown_taxa, *target_records.root_taxa]:
        results['ncbi_urls'][taxon] = {
            'blast': None,
            'taxonomy': None,
        }

    return results, is_error


def _ncbi_target_tasks(ncbi_taxa, ncbi_lower_taxa, locus, query_dir,
                       is_bold):
    """Return coverage tasks for targets resolved through NCBI only.

    Every such target gets a record count by taxid (flag 5.1); in BOLD mode
    the count is skipped when BOLD cannot count at the target's NCBI rank.
    Targets with a COL genus record (genus fallback) also get related-species
    coverage.
    """
    tasks = []
    for name, target in ncbi_taxa.items():
        rank_str = RANK.to_string(target.rank)
        if is_bold and rank_str not in BOLD_COUNT_RANKS:
            msg = (
                f"BOLD record counts are not available for '{name}' because"
                f" its NCBI rank ({rank_str}) is not one of:"
                f" {', '.join(BOLD_COUNT_RANKS)}.")
            logger.info(msg)
            errors.write(
                errors.LOCATIONS.DB_COVERAGE,
                msg,
                query_dir=query_dir,
                context={'target': name},
            )
        else:
            tasks.append(
                (get_target_coverage, target.taxid, target, locus, is_bold))
        if name in ncbi_lower_taxa:
            tasks.append(
                (get_related_coverage, target, locus, query_dir, is_bold))
    return tasks


def _draw_occurrence_maps(
    target_gbif_records,
    higher_target_gbif_records,
    query_dir,
):
    """Fetch occurrence data and draw world maps showing taxon distribution."""
    taxa = {
        **target_gbif_records,
        **higher_target_gbif_records,
    }
    for target, gbif_target in taxa.items():
        if not gbif_target.key:
            logger.warning(
                f"No GBIF taxon key found for target"
                f" '{target}'. Occurrence map will not be generated for this"
                " target.")
            continue

        path = query_dir / config.get_map_filename_for_target(
            gbif_target.taxon)
        if gbif_target.rank > RANK.GENUS or not gbif_target.rank:
            rank_str = RANK.to_string(gbif_target.rank)
            if gbif_target.rank:
                msg = (
                    f'Skipping occurrence map for target {gbif_target.taxon} -'
                    f' rank {rank_str} above Genus level.'
                )
                img_msg = (
                    f"Occurrence maps are only generated for taxa at rank"
                    f" genus or species.\nTarget rank is {rank_str}."
                )
            else:
                msg = (
                    f'Skipping occurrence map for target {gbif_target.taxon} -'
                    ' rank is unknown.'
                )
                img_msg = (
                    "Occurrence maps are only generated for taxa at rank"
                    " genus or species.\nTarget rank is unknown."
                )
            logger.info(msg)
            draw_placeholder_map(
                path,
                message=img_msg,
            )
        else:
            try:
                occurrence_id = gbif_target.occurrence_taxon_id
                logger.info(
                    f"Writing occurrence map for"
                    f" '{target}' (taxon key: {gbif_target.key}, occurrence"
                    f" COL ID: {occurrence_id}) to file '{path}'..."
                )
                draw_occurrence_map(occurrence_id, path)
            except Exception as e:
                msg = ("Taxon distribution map could not be generated due to"
                       " an error in the GBIF occurrence.")
                logger.error(f'{msg} Target: "{target}" Exception: {e}')
                errors.write(
                    errors.LOCATIONS.DB_COVERAGE,
                    msg,
                    exc=e,
                    context={'target': target},
                    query_dir=query_dir,
                )


def failed_coverage(query_dir, exc: Exception):
    """Record an unexpected failure of the assessment, in coverage mode.

    The error is logged for display in the report, and ERR flags and an empty
    result are produced for the target taxon, so that the report can show what
    went wrong. Without this, the task would fail and leave no outputs.
    """
    taxon = config.get_pmi_for_query(query_dir)
    msg = (
        f"Database coverage assessment failed for target taxon '{taxon}'"
        f" because of an unexpected error ({type(exc).__name__}: {exc})."
        " This taxon could not be evaluated. Please try re-running the"
        " analysis; if the problem persists, report this error to the"
        " workflow maintainers."
    )
    logger.error(msg, exc_info=exc)
    errors.write(
        errors.LOCATIONS.DB_COVERAGE,
        msg,
        exc=exc,
        query_dir=query_dir,
        context={"target": taxon},
    )
    coverage = {
        'candidate': {},
        'toi': {},
        'pmi': {
            taxon: {'target': None, 'related': None, 'country': None},
        },
    }
    _set_flags(coverage, query_dir, {}, root_taxa=[])
    return {
        'coverage': coverage,
        'ncbi_urls': {taxon: {'blast': None, 'taxonomy': None}},
    }


def _set_flags(
    db_coverage,
    query_dir,
    higher_target_gbif_records,
    root_taxa=(),
):
    """Set flags 5.1 - 5.3 (DB coverage) for each target.

    Targets in `higher_target_gbif_records` (family to phylum) and
    `root_taxa` (kingdom, domain or COL root) are not assessed, so all three
    flags are NA for them.
    """
    def set_target_coverage_flag(
        target,
        target_type,
        count,
        higher_taxon=False,
    ):
        if higher_taxon:
            flag_value = FLAGS.NA
        elif count is None:
            logger.warning(
                f"Could not set DB coverage flags 5.* for target '{target}'"
                f" ({target_type}) - species counts are None but expected"
                " a dict. This indicates an error has occurred above.")
            flag_value = FLAGS.ERROR
        elif not isinstance(count, int):
            raise ValueError(
                f"Unexpected count value for target"
                f" ({target_type}) '{target}': {count}.")
        elif count > config.criteria.db_cov_target_min_a:
            flag_value = FLAGS.A
        elif count > config.criteria.db_cov_target_min_b:
            flag_value = FLAGS.B
        else:
            flag_value = FLAGS.C
        Flag.write(
            query_dir,
            FLAGS.DB_COVERAGE_TARGET,
            flag_value,
            target=target,
            target_type=target_type,
        )

    def set_related_coverage_flag(
        target,
        target_type,
        species_counts,
        higher_taxon=False,
    ):
        if higher_taxon:
            flag_value = FLAGS.NA
        elif species_counts is None:
            logger.warning(
                f"Could not set DB coverage flags 5.* for target '{target}'"
                f" ({target_type}) - species counts are None but expected"
                " a dict. This indicates an error has occurred above.")
            flag_value = FLAGS.ERROR
        elif isinstance(species_counts, str):
            raise ValueError(
                f"Unexpected str count value for related"
                f" species ({target_type}) '{target}': {species_counts}.")
        else:
            total_species = len(species_counts)
            if total_species:
                represented_species = len([
                    count for count in species_counts.values()
                    if count and count > 0
                ])
                percent_coverage = 100 * represented_species / total_species
                if percent_coverage > config.criteria.db_cov_related_min_a:
                    flag_value = FLAGS.A
                elif percent_coverage > config.criteria.db_cov_related_min_b:
                    flag_value = FLAGS.B
                else:
                    flag_value = FLAGS.C
            else:
                flag_value = FLAGS.ERROR
                errors.write(
                    errors.LOCATIONS.DB_COVERAGE_RELATED,
                    f"No related species found in genus '{target}'."
                    " This indicates an error in the GBIF API, since we would"
                    " expect at least the target species to be present.",
                    context={
                        'target': target,
                        'target_type': target_type,
                    },
                    query_dir=query_dir,
                )
        Flag.write(
            query_dir,
            FLAGS.DB_COVERAGE_RELATED,
            flag_value,
            target=target,
            target_type=target_type,
        )

    def set_country_coverage_flag(
        target,
        target_type,
        species_counts,
        higher_taxon=False,
    ):
        if higher_taxon or species_counts == FLAGS.NA:
            flag_value = FLAGS.NA
        elif species_counts is None:
            logger.warning(
                f"Could not set DB coverage flags 5.* for target '{target}'"
                f" ({target_type}) - species counts are None but expected"
                " a dict. This indicates an error has occurred above.")
            flag_value = FLAGS.ERROR
        else:
            total_species = len(species_counts)
            represented_species = len([
                count for count in species_counts.values()
                if count and count > 0
            ])
            unrepresented = total_species - represented_species
            if not species_counts:
                flag_value = FLAGS.C
            elif not unrepresented:
                flag_value = FLAGS.A
            else:
                flag_value = FLAGS.B
        Flag.write(
            query_dir,
            FLAGS.DB_COVERAGE_RELATED_COUNTRY,
            flag_value,
            target=target,
            target_type=target_type,
        )

    for target_type, target_data in db_coverage.items():
        for target_species, coverage_data in target_data.items():
            not_assessed = (
                target_species in higher_target_gbif_records
                or target_species in root_taxa
            )
            try:
                set_target_coverage_flag(
                    target_species,
                    target_type,
                    coverage_data['target'],
                    higher_taxon=not_assessed,
                )
                set_related_coverage_flag(
                    target_species,
                    target_type,
                    coverage_data['related'],
                    higher_taxon=not_assessed,
                )
                set_country_coverage_flag(
                    target_species,
                    target_type,
                    coverage_data['country'],
                    higher_taxon=not_assessed,
                )
            except Exception as exc:
                raise RuntimeError(
                    f"Error setting flags for target ({target_type})"
                    f" '{target_species}'. Exception: {exc}"
                ) from exc
