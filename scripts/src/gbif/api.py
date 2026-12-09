"""Shared constants and helpers for querying GBIF against the COL backbone.

GBIF has migrated from the legacy GBIF Backbone Taxonomy
(``d7dddbf4-2cf0-4f39-9b2a-bb099caae36c``) to the Catalogue of Life
eXtended Release (COL) as its default taxonomic backbone. The v1 API
endpoints (``/v1/species/suggest``, ``/v1/species/search``,
``/v1/species/{key}``) still return the same flat schema when queried
against COL via ``datasetKey``/``checklistKey`` - only the key spaces
change (see module docstrings in relatives.py and taxonomy.py).

Occurrence searches take a COL taxonID, but GBIF's occurrence index can be
built from a newer COL release than the v1 species index, so the v1
``taxonID`` of a taxon may find no occurrence records at all (issue #388).
The v2 match endpoint (``/v2/species/match``) uses the same COL release as
the occurrence index, so ``match_occurrence_taxon_id`` is used to get the ID
for occurrence searches.
"""

import logging

import pygbif
from pygbif.gbifutils import gbif_GET

from src.utils.throttle import ENDPOINTS, Throttle

logger = logging.getLogger(__name__)

COL_CHECKLIST_KEY = '7ddf754f-d193-4cc9-b351-99906754a03b'
GBIF_SUGGEST_URL = 'https://api.gbif.org/v1/species/suggest'
GBIF_MATCH_V2_URL = 'https://api.gbif.org/v2/species/match'
EXACT_MATCH_TYPE = 'EXACT'


def name_suggest(q=None, rank=None, limit=20, higher_taxon_key=None):
    """Call /v1/species/suggest against the COL checklist.

    pygbif.species.name_suggest documents a `datasetKey` argument but
    drops it before building the request (pygbif 0.6.5, 0.6.6 and
    current master: pygbif/species/name_suggest.py:4,39-40), so results
    come back from every checklist instead of just COL. Upstream issue
    to be filed. Call the endpoint directly until that's fixed.
    """
    args = {
        'q': q,
        'rank': rank,
        'limit': limit,
        'datasetKey': COL_CHECKLIST_KEY,
        'higherTaxonKey': higher_taxon_key,
    }
    return gbif_GET(GBIF_SUGGEST_URL, args)


def name_usage(usage_key) -> dict:
    """Fetch the full /v1/species/{key} record for a usage key (cached)."""
    throttle = Throttle(ENDPOINTS.GBIF_FAST)
    return throttle.with_retry(
        pygbif.species.name_usage,
        kwargs={'key': usage_key},
        with_cache=True,
        task_description=f"GBIF name_usage: key={usage_key}",
    ) or {}


def get_col_taxon_id(usage_key) -> str:
    """Resolve a v1 usage key to its COL taxonID (cached)."""
    return name_usage(usage_key).get('taxonID')


def get_usage_key(col_id) -> int:
    """Resolve a COL taxonID to its current v1 usage key (cached).

    The v1 integer key is an internal GBIF ID that may be reassigned
    when GBIF reloads the COL checklist, so it's resolved at runtime
    from the stable COL taxonID rather than stored directly.
    """
    throttle = Throttle(ENDPOINTS.GBIF_FAST)
    res = throttle.with_retry(
        pygbif.species.name_usage,
        kwargs={'datasetKey': COL_CHECKLIST_KEY, 'sourceId': col_id},
        with_cache=True,
        task_description=f"GBIF name_usage: sourceId={col_id}",
    )
    return res['results'][0]['key']


def match_occurrence_taxon_id(
    name: str,
    rank: str,
    kingdom: str = None,
    phylum: str = None,
    family: str = None,
) -> str | None:
    """Return the COL taxonID that GBIF occurrence records use for a taxon.

    Calls /v2/species/match against the COL checklist (cached). The higher
    taxa are optional hints that tell homonyms apart (e.g. the insect and
    the bacterial genus *Planococcus*). Returns None unless GBIF reports an
    exact match with the same canonical name and rank.
    """
    args = {
        'checklistKey': COL_CHECKLIST_KEY,
        'scientificName': name,
        'taxonRank': rank.upper(),
    }
    hints = {'kingdom': kingdom, 'phylum': phylum, 'family': family}
    args.update({k: v for k, v in hints.items() if v is not None})
    throttle = Throttle(ENDPOINTS.GBIF_FAST)
    res = throttle.with_retry(
        gbif_GET,
        args=[GBIF_MATCH_V2_URL, args],
        with_cache=True,
        task_description=f"GBIF v2 match: {name} ({rank})",
    ) or {}
    usage = res.get('usage') or {}
    match_type = (res.get('diagnostics') or {}).get('matchType')
    if (
        match_type == EXACT_MATCH_TYPE
        and (usage.get('rank') or '').upper() == rank.upper()
        and (usage.get('canonicalName') or '').lower() == name.lower()
    ):
        return usage.get('key')
    logger.info(
        f"GBIF v2 match for '{name}' ({rank}) was not accepted:"
        f" matchType={match_type}, key={usage.get('key')},"
        f" name={usage.get('canonicalName')}, rank={usage.get('rank')}."
    )
    return None
