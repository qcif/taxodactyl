import json
import logging
import unittest
from pathlib import Path
from unittest.mock import patch

from src.gbif import api
from src.gbif.relatives import (
    GBIFRecord,
    GBIFRecordNotFound,
    OccurrenceTaxonNotFound,
    RelatedTaxaGBIF,
    _break_tie,
    is_root_taxon,
    tie_break_message,
)

TEST_DATA_DIR = Path(__file__).parent / 'test-data'
GBIF_NAME_LOOKUP_RESPONSE = TEST_DATA_DIR / 'gbif_related_species.json'
GBIF_OCCURRENCE_RESPONSE = TEST_DATA_DIR / 'gbif_related_country.json'

logging.disable(logging.CRITICAL)

# Cheiloxena, resolved live against the COL checklist (see
# scripts/tasks/01-gbif-api-refactor.md).
GENUS_KEY = 291531514       # v1 usage key
GENUS_TAXON_ID = 'MT4JJ'    # COL taxonID

# Pseudococcus (issue #388): the v1 species index and the occurrence index
# use different COL releases, so the genus has a different taxonID in each.
PSEUDOCOCCUS_KEY = 304123662
PSEUDOCOCCUS_V1_ID = '6ZP5'
PSEUDOCOCCUS_OCCURRENCE_ID = 'SCPSQ'
PSEUDOCOCCUS_SUGGEST = {
    'key': PSEUDOCOCCUS_KEY,
    'canonicalName': 'Pseudococcus',
    'genus': 'Pseudococcus',
    'genusKey': PSEUDOCOCCUS_KEY,
    'kingdom': 'Animalia',
    'phylum': 'Arthropoda',
    'family': 'Pseudococcidae',
    'kingdomKey': 296374190,
    'rank': 'GENUS',
    'status': 'ACCEPTED',
}
PSEUDOCOCCUS_V2_MATCH = {
    'usage': {
        'key': PSEUDOCOCCUS_OCCURRENCE_ID,
        'canonicalName': 'Pseudococcus',
        'rank': 'GENUS',
        'authorship': 'Westwood, 1840',
    },
    'diagnostics': {'matchType': 'EXACT'},
}


class TestFetchRelatedSpecies(unittest.TestCase):

    @patch('src.utils.cache.get', return_value=None)
    @patch('pygbif.species.name_lookup')
    def test_it_can_fetch_the_correct_relatives(
        self,
        mock_search,
        mock_cache_get,
    ):
        mock_search.return_value = json.loads(
            GBIF_NAME_LOOKUP_RESPONSE.read_text())
        mock_search.__name__ = 'name_lookup'
        taxon = RelatedTaxaGBIF('Cheiloxena aitori')
        self.assertEqual(len(taxon.relatives), 8)
        self.assertEqual(taxon.genus_key, GENUS_KEY)
        mock_search.assert_called_once()

    @patch('src.utils.cache.get', return_value=None)
    @patch('pygbif.species.name_lookup')
    @patch('pygbif.species.name_usage')
    @patch('pygbif.occurrences.search')
    def test_request_country(
        self,
        mock_occurence_search,
        mock_name_usage,
        mock_search,
        mock_cache_get,
    ):
        mock_search.return_value = json.loads(
            GBIF_NAME_LOOKUP_RESPONSE.read_text())
        mock_search.__name__ = 'name_lookup'
        mock_name_usage.__name__ = 'name_usage'
        mock_name_usage.return_value = {'taxonID': GENUS_TAXON_ID}
        mock_occurence_search.return_value = json.loads(
            GBIF_OCCURRENCE_RESPONSE.read_text())
        mock_occurence_search.__name__ = 'search'
        relatives = RelatedTaxaGBIF('Cheiloxena aitori')
        with patch(
            'src.gbif.relatives.api.match_occurrence_taxon_id',
            return_value=GENUS_TAXON_ID,
        ):
            species_for_country = relatives.for_country('AU')

        mock_search.assert_called_once_with(
            rank='species',
            higherTaxonKey=GENUS_KEY,
            datasetKey=api.COL_CHECKLIST_KEY,
            limit=500,
            offset=0,
        )
        occurrence_call_kwargs = mock_occurence_search.call_args.kwargs
        self.assertEqual(
            occurrence_call_kwargs['checklistKey'], api.COL_CHECKLIST_KEY)
        self.assertEqual(
            occurrence_call_kwargs['genusKey'], GENUS_TAXON_ID)
        self.assertIsInstance(occurrence_call_kwargs['genusKey'], str)
        self.assertEqual(len(species_for_country), 5)

    @patch('src.utils.cache.get', return_value=None)
    @patch('src.gbif.api.name_suggest')
    def test_classification_filter(
        self,
        mock_suggest,
        mock_cache_get,
    ):
        """Test RelatedTaxaGBIF with classification parameter.

        Filtering by classification now happens server-side via
        `higherTaxonKey`, so this is a request-shape test: GBIF is trusted
        to return only records under the given classification.
        """
        classification = {
            'gbif_col': 'N',
            'ncbi': {
                'rank': 'kingdom',
                'taxon': 'animalia',
            },
        }
        mock_suggest.__name__ = 'name_suggest'
        mock_suggest.return_value = [
            {
                'canonicalName': 'Prunella',
                'class': 'Aves',
                'classKey': 299343440,
                'family': 'Prunellidae',
                'familyKey': 299375658,
                'genus': 'Prunella',
                'genusKey': 299375662,
                'key': 299375662,
                'kingdom': 'Animalia',
                'kingdomKey': 296374190,
                'order': 'Passeriformes',
                'orderKey': 299358380,
                'parent': 'Prunellidae',
                'parentKey': 299375658,
                'phylum': 'Chordata',
                'phylumKey': 299312263,
                'rank': 'GENUS',
                'scientificName': 'Prunella Vieillot, 1816',
                'status': 'ACCEPTED',
                'synonym': False,
            },
        ]

        with patch(
            'src.gbif.relatives.api.get_usage_key',
            return_value=296374190,
        ) as mock_get_usage_key, patch(
            'src.gbif.relatives.api.get_col_taxon_id',
            return_value='N4KV',
        ):
            taxon = RelatedTaxaGBIF(
                'Prunella',
                classification=classification,
            )

        mock_get_usage_key.assert_called_once_with('N')
        self.assertEqual(taxon.key, 299375662)
        self.assertEqual(taxon.genus_key, 299375662)
        mock_suggest.assert_called_once_with(
            q='Prunella',
            limit=20,
            higher_taxon_key=296374190,
        )

    @patch('src.utils.cache.get', return_value=None)
    @patch('src.gbif.api.name_suggest')
    def test_extinct_records_are_excluded(
        self,
        mock_suggest,
        mock_cache_get,
    ):
        """GBIFRecord.is_extinct must read `extinct`, not `isExtinct`."""
        mock_suggest.__name__ = 'name_suggest'
        mock_suggest.return_value = [
            {
                'key': 1,
                'canonicalName': 'Palaeotherium magnum',
                'genusKey': 1,
                'kingdomKey': 296374190,
                'rank': 'SPECIES',
                'status': 'ACCEPTED',
                'extinct': True,
            },
        ]
        with self.assertRaises(GBIFRecordNotFound):
            RelatedTaxaGBIF('Palaeotherium magnum')

    @patch('src.utils.cache.get', return_value=None)
    @patch('src.gbif.api.name_suggest', return_value=[])
    def test_not_found_message_mentions_col(
        self,
        mock_suggest,
        mock_cache_get,
    ):
        """A name with no COL record is explained, not called incorrect."""
        mock_suggest.__name__ = 'name_suggest'
        with self.assertRaises(GBIFRecordNotFound) as ctx:
            RelatedTaxaGBIF('Apple hammerhead viroid')
        message = str(ctx.exception)
        self.assertIn('Catalogue of Life (COL)', message)
        self.assertIn('Apple hammerhead viroid', message)
        self.assertNotIn('check that this species name is correct', message)

    @patch('src.utils.cache.get', return_value=None)
    @patch('pygbif.species.name_usage')
    @patch('src.gbif.api.name_suggest')
    def test_synonym_resolved_via_accepted_key(
        self,
        mock_suggest,
        mock_name_usage,
        mock_cache_get,
    ):
        """Synonym records with `acceptedKey` should use it directly,
        rather than guessing from speciesKey/genusKey/etc."""
        mock_suggest.__name__ = 'name_suggest'
        mock_suggest.return_value = [
            {
                'key': 100,
                'canonicalName': 'Old name',
                'genusKey': 1,
                'speciesKey': 999,  # would be picked if acceptedKey ignored
                'kingdomKey': 296374190,
                'rank': 'SPECIES',
                'status': 'SYNONYM',
                'acceptedKey': 200,
            },
        ]
        mock_name_usage.__name__ = 'name_usage'
        mock_name_usage.return_value = {
            'key': 200,
            'canonicalName': 'New name',
            'genusKey': 1,
            'kingdomKey': 296374190,
            'rank': 'SPECIES',
            'status': 'ACCEPTED',
            'taxonID': 'ABCDE',
        }
        taxon = RelatedTaxaGBIF('Old name')
        self.assertEqual(taxon.key, 200)
        mock_name_usage.assert_called_once_with(key=200, limit=1)

    @patch('src.utils.cache.get', return_value=None)
    @patch('pygbif.species.name_usage')
    @patch('pygbif.occurrences.search')
    @patch('src.gbif.api.name_suggest')
    def test_for_country_matches_string_facets_to_taxon_id(
        self,
        mock_suggest,
        mock_occurrence_search,
        mock_name_usage,
        mock_cache_get,
    ):
        """Occurrence facets return COL taxon IDs (strings), which must be
        matched against `taxon_id`, not cast to `int` and matched against
        the legacy `species_key`."""
        mock_suggest.__name__ = 'name_suggest'
        mock_suggest.return_value = [
            {
                'key': GENUS_KEY,
                'canonicalName': 'Cheiloxena aitori',
                'genusKey': GENUS_KEY,
                'kingdomKey': 296374190,
                'rank': 'SPECIES',
                'status': 'ACCEPTED',
            },
        ]
        mock_name_usage.__name__ = 'name_usage'
        mock_name_usage.return_value = {'taxonID': GENUS_TAXON_ID}
        mock_occurrence_search.__name__ = 'search'
        mock_occurrence_search.return_value = {
            'results': [],
            'endOfRecords': True,
            'facets': [
                {
                    'field': 'SPECIES_KEY',
                    'counts': [{'name': 'MT4KV', 'count': 3}],
                },
            ],
        }

        taxon = RelatedTaxaGBIF('Cheiloxena aitori')
        taxon.__dict__['relatives'] = [
            GBIFRecord({
                'key': 2,
                'canonicalName': 'Cheiloxena westwoodii',
                'taxonID': 'MT4KV',
                'rank': 'SPECIES',
                'status': 'ACCEPTED',
            }),
            GBIFRecord({
                'key': 3,
                'canonicalName': 'Cheiloxena other',
                'taxonID': 'ZZZZZ',
                'rank': 'SPECIES',
                'status': 'ACCEPTED',
            }),
        ]

        result = taxon.for_country('AU')
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].taxon_id, 'MT4KV')


def _pseudococcus_relative(taxon_id, name):
    return GBIFRecord({
        'key': taxon_id,
        'canonicalName': name,
        'taxonID': taxon_id,
        'rank': 'SPECIES',
        'status': 'ACCEPTED',
    })


def _occurrence_response(species_ids=(), count=0):
    return {
        'results': [],
        'endOfRecords': True,
        'count': count,
        'facets': [
            {
                'field': 'SPECIES_KEY',
                'counts': [{'name': i, 'count': 1} for i in species_ids],
            },
        ] if species_ids else [],
    }


@patch('src.utils.cache.get', return_value=None)
@patch('src.gbif.relatives.api.match_occurrence_taxon_id')
@patch('pygbif.occurrences.search')
@patch('pygbif.species.name_usage')
@patch('src.gbif.api.name_suggest')
class TestOccurrenceTaxonId(unittest.TestCase):
    """Occurrence searches use the occurrence index's COL taxonID (#388)."""

    def _setup(
        self,
        mock_suggest,
        mock_name_usage,
        mock_occurrence_search,
        mock_match,
        mock_cache_get,
        country_ids=(),
        worldwide_count=0,
        matched_id=PSEUDOCOCCUS_OCCURRENCE_ID,
    ):
        mock_suggest.__name__ = 'name_suggest'
        mock_suggest.return_value = [PSEUDOCOCCUS_SUGGEST]
        mock_name_usage.__name__ = 'name_usage'
        mock_name_usage.return_value = {'taxonID': PSEUDOCOCCUS_V1_ID}
        mock_match.return_value = matched_id

        def search(**kwargs):
            if 'country' in kwargs:
                return _occurrence_response(country_ids)
            return _occurrence_response(count=worldwide_count)

        mock_occurrence_search.__name__ = 'search'
        mock_occurrence_search.side_effect = search
        taxon = RelatedTaxaGBIF('Pseudococcus')
        taxon.__dict__['relatives'] = [
            _pseudococcus_relative('78DG8', 'Pseudococcus longispinus'),
            _pseudococcus_relative('78DGB', 'Pseudococcus viburni'),
        ]
        return taxon

    def _country_call_kwargs(self, mock_occurrence_search):
        return next(
            c.kwargs for c in mock_occurrence_search.call_args_list
            if 'country' in c.kwargs
        )

    def test_country_search_uses_v2_genus_id(self, *mocks):
        taxon = self._setup(*mocks, country_ids=['78DG8'])
        mock_suggest, _, mock_occurrence_search, mock_match, _ = mocks
        result = taxon.for_country('AU')
        self.assertEqual(
            self._country_call_kwargs(mock_occurrence_search)['genusKey'],
            PSEUDOCOCCUS_OCCURRENCE_ID,
        )
        mock_match.assert_called_once_with(
            'Pseudococcus',
            'GENUS',
            kingdom='Animalia',
            phylum='Arthropoda',
            family='Pseudococcidae',
        )
        self.assertEqual(
            [r.taxon_id for r in result], ['78DG8'])

    def test_country_search_falls_back_to_v1_genus_id(self, *mocks):
        taxon = self._setup(*mocks, country_ids=['78DG8'], matched_id=None)
        mock_occurrence_search = mocks[2]
        taxon.for_country('AU')
        self.assertEqual(
            self._country_call_kwargs(mock_occurrence_search)['genusKey'],
            PSEUDOCOCCUS_V1_ID,
        )

    def test_no_occurrences_worldwide_raises(self, *mocks):
        taxon = self._setup(*mocks, worldwide_count=0)
        mock_occurrence_search = mocks[2]
        with self.assertRaises(OccurrenceTaxonNotFound) as ctx:
            taxon.for_country('AU')
        self.assertEqual(
            str(ctx.exception),
            "Country coverage could not be assessed for genus 'Pseudococcus':"
            " GBIF's occurrence records could not be matched to this genus"
            " (COL ID 'SCPSQ'). This is a problem with the GBIF lookup, not"
            " evidence that no species of this genus occur in AU.",
        )
        worldwide_kwargs = mock_occurrence_search.call_args_list[-1].kwargs
        self.assertEqual(worldwide_kwargs, {
            'genusKey': PSEUDOCOCCUS_OCCURRENCE_ID,
            'checklistKey': api.COL_CHECKLIST_KEY,
            'limit': 0,
        })

    def test_none_in_country_with_occurrences_elsewhere(self, *mocks):
        taxon = self._setup(*mocks, worldwide_count=7669)
        self.assertEqual(taxon.for_country('AU'), [])

    def test_no_facet_matching_a_relative_raises(self, *mocks):
        taxon = self._setup(*mocks, country_ids=['AAAAA', 'BBBBB'])
        with self.assertRaises(OccurrenceTaxonNotFound) as ctx:
            taxon.for_country('AU')
        self.assertIn(
            "none of the 2 species GBIF reports in AU match the species"
            " list for this genus (COL ID 'SCPSQ')",
            str(ctx.exception),
        )

    def test_partial_facet_match_returns_matched_relatives(self, *mocks):
        taxon = self._setup(*mocks, country_ids=['78DGB', 'AAAAA'])
        result = taxon.for_country('AU')
        self.assertEqual([r.taxon_id for r in result], ['78DGB'])

    def test_map_id_uses_v2_match(self, *mocks):
        taxon = self._setup(*mocks)
        mock_match = mocks[3]
        mock_match.reset_mock()
        self.assertEqual(
            taxon.occurrence_taxon_id, PSEUDOCOCCUS_OCCURRENCE_ID)
        mock_match.assert_called_once_with(
            'Pseudococcus',
            'GENUS',
            kingdom='Animalia',
            phylum='Arthropoda',
            family='Pseudococcidae',
        )

    def test_map_id_falls_back_to_record_taxon_id(self, *mocks):
        taxon = self._setup(*mocks, matched_id=None)
        self.assertEqual(taxon.occurrence_taxon_id, PSEUDOCOCCUS_V1_ID)


@patch('src.utils.cache.get', return_value=None)
@patch('src.gbif.api.gbif_GET')
class TestMatchOccurrenceTaxonId(unittest.TestCase):
    """api.match_occurrence_taxon_id accepts only exact same-name matches."""

    def _match(self, mock_gbif_get, response, **hints):
        mock_gbif_get.__name__ = 'gbif_GET'
        mock_gbif_get.return_value = response
        return api.match_occurrence_taxon_id('Pseudococcus', 'genus', **hints)

    def _response(self, match_type='EXACT', **usage):
        return {
            'usage': {**PSEUDOCOCCUS_V2_MATCH['usage'], **usage},
            'diagnostics': {'matchType': match_type},
        }

    def test_request_sends_only_given_hints(self, mock_gbif_get, _):
        self._match(
            mock_gbif_get,
            PSEUDOCOCCUS_V2_MATCH,
            kingdom='Animalia',
            family='Pseudococcidae',
        )
        mock_gbif_get.assert_called_once_with(
            api.GBIF_MATCH_V2_URL,
            {
                'checklistKey': api.COL_CHECKLIST_KEY,
                'scientificName': 'Pseudococcus',
                'taxonRank': 'GENUS',
                'kingdom': 'Animalia',
                'family': 'Pseudococcidae',
            },
        )

    def test_exact_same_name_and_rank_returns_key(self, mock_gbif_get, _):
        self.assertEqual(
            self._match(mock_gbif_get, PSEUDOCOCCUS_V2_MATCH),
            PSEUDOCOCCUS_OCCURRENCE_ID,
        )

    def test_rejected_matches_return_none(self, mock_gbif_get, _):
        cases = {
            'higher rank': self._response(
                'HIGHERRANK',
                key='CRRY6',
                canonicalName='Bacteria',
                rank='DOMAIN',
            ),
            'no match': {'diagnostics': {'matchType': 'NONE'}},
            'different rank': self._response(rank='SUBGENUS'),
            'different name': self._response(canonicalName='Planococcus'),
        }
        for case, response in cases.items():
            with self.subTest(case=case):
                self.assertIsNone(self._match(mock_gbif_get, response))


class TestIsRootTaxon(unittest.TestCase):

    def test_kingdom_domain_and_root_names(self):
        for name in ('Fungi', 'fungi', ' Viruses ', 'metazoa'):
            with self.subTest(name=name):
                self.assertTrue(is_root_taxon(name))

    def test_lower_taxa_and_partial_matches(self):
        for name in ('Drosophila', 'Fungus gnat'):
            with self.subTest(name=name):
                self.assertFalse(is_root_taxon(name))


class TestNameSuggestWrapper(unittest.TestCase):
    """api.name_suggest exists specifically because pygbif silently drops
    `datasetKey` (see api.py docstring), so its request-building must be
    tested directly against the underlying `gbif_GET` call rather than
    through a mock of `name_suggest` itself."""

    @patch('src.gbif.api.gbif_GET')
    def test_name_suggest_builds_expected_request(self, mock_gbif_get):
        api.name_suggest(q='Prunella', limit=20, higher_taxon_key=296374190)

        mock_gbif_get.assert_called_once_with(
            api.GBIF_SUGGEST_URL,
            {
                'q': 'Prunella',
                'rank': None,
                'limit': 20,
                'datasetKey': api.COL_CHECKLIST_KEY,
                'higherTaxonKey': 296374190,
            },
        )


if __name__ == '__main__':
    unittest.main()


# Duplicate accepted COL genus records named 'Drosophila' (issue #351).
DROSOPHILA_KEY = 298353264
DROSOPHILA_EMPTY_KEY = 314480147
DROSOPHILA_SUGGEST = {
    DROSOPHILA_KEY: {
        'key': DROSOPHILA_KEY,
        'scientificName': 'Drosophila Fallén, 1823',
        'canonicalName': 'Drosophila',
        'genusKey': DROSOPHILA_KEY,
        'kingdomKey': 296374190,
        'rank': 'GENUS',
        'status': 'ACCEPTED',
    },
    DROSOPHILA_EMPTY_KEY: {
        'key': DROSOPHILA_EMPTY_KEY,
        'scientificName': 'Drosophila Fallen-Nominotypical',
        'canonicalName': 'Drosophila',
        'genusKey': DROSOPHILA_EMPTY_KEY,
        'kingdomKey': 296374190,
        'rank': 'GENUS',
        'status': 'ACCEPTED',
    },
}
DROSOPHILA_USAGE = {
    DROSOPHILA_KEY: {
        'authorship': 'Fallén, 1823',
        'publishedIn': 'Fallén, C.F. (1823) Geomyzides Sveciae.',
        'taxonID': 'BXWZ6',
        'numDescendants': 2427,
    },
    DROSOPHILA_EMPTY_KEY: {
        'authorship': 'Fallen-Nominotypical',
        'publishedIn': None,
        'taxonID': '87FQG',
        'numDescendants': 0,
    },
}

# A COL species listed twice by suggest: accepted, and a subgenus-form
# synonym that resolves to the same key (issue #389).
BRUCHOPHAGUS_KEY = 296496790
BRUCHOPHAGUS_SYNONYM_KEY = 296496792
BRUCHOPHAGUS_SUGGEST = {
    BRUCHOPHAGUS_KEY: {
        'key': BRUCHOPHAGUS_KEY,
        'scientificName': 'Bruchophagus abnormis Zerova, 1984',
        'canonicalName': 'Bruchophagus abnormis',
        'rank': 'SPECIES',
        'status': 'ACCEPTED',
        'acceptedKey': None,
        'speciesKey': BRUCHOPHAGUS_KEY,
        'genusKey': 296495891,
        'kingdomKey': 296374190,
    },
    BRUCHOPHAGUS_SYNONYM_KEY: {
        'key': BRUCHOPHAGUS_SYNONYM_KEY,
        'scientificName': (
            'Bruchophagus (Bruchophagus) abnormis Zerova, 1984'),
        'canonicalName': 'Bruchophagus abnormis',
        'rank': 'SPECIES',
        'status': 'SYNONYM',
        'acceptedKey': None,
        'speciesKey': BRUCHOPHAGUS_KEY,
        'genusKey': 296495891,
        'kingdomKey': 296374190,
    },
}
BRUCHOPHAGUS_USAGE = {
    'key': BRUCHOPHAGUS_KEY,
    'scientificName': 'Bruchophagus abnormis Zerova, 1984',
    'canonicalName': 'Bruchophagus abnormis',
    'authorship': 'Zerova, 1984',
    'rank': 'SPECIES',
    'taxonomicStatus': 'ACCEPTED',
    'taxonID': '5WSPP',
    'speciesKey': BRUCHOPHAGUS_KEY,
    'genusKey': 296495891,
    'kingdomKey': 296374190,
    'numDescendants': 0,
}


def _record(**data):
    data.setdefault('canonicalName', 'Taxon')
    data.setdefault('rank', 'GENUS')
    data.setdefault('status', 'ACCEPTED')
    return GBIFRecord(data)


@patch('src.utils.cache.get', return_value=None)
@patch('pygbif.species.name_usage')
@patch('src.gbif.api.name_suggest')
class TestDuplicateNameTieBreak(unittest.TestCase):
    """Same-name, same-rank accepted records are chosen deterministically."""

    def _setup(self, mock_suggest, mock_name_usage, suggest_keys):
        mock_suggest.__name__ = 'name_suggest'
        mock_suggest.return_value = [
            dict(DROSOPHILA_SUGGEST[key]) for key in suggest_keys
        ]
        mock_name_usage.__name__ = 'name_usage'
        mock_name_usage.side_effect = (
            lambda key, **kw: dict(DROSOPHILA_USAGE[key]))

    def test_empty_duplicate_listed_first_is_rejected(
        self, mock_suggest, mock_name_usage, mock_cache_get,
    ):
        self._setup(
            mock_suggest, mock_name_usage,
            [DROSOPHILA_EMPTY_KEY, DROSOPHILA_KEY])
        taxon = RelatedTaxaGBIF('Drosophila')
        self.assertEqual(taxon.key, DROSOPHILA_KEY)
        self.assertEqual(taxon.record.taxon_id, 'BXWZ6')
        self.assertIsNone(taxon.from_synonym)
        self.assertEqual(
            taxon.tie_break['chosen'],
            (DROSOPHILA_KEY, 'Drosophila Fallén, 1823'))
        self.assertEqual(
            taxon.tie_break['rejected'],
            [(DROSOPHILA_EMPTY_KEY, 'Drosophila Fallen-Nominotypical')])
        # One enrichment lookup per tied record; none for the taxonID.
        self.assertEqual(mock_name_usage.call_count, 2)
        self.assertEqual(
            taxon.tie_break['descendants'],
            {DROSOPHILA_KEY: 2427, DROSOPHILA_EMPTY_KEY: 0})
        self.assertEqual(
            tie_break_message(taxon.tie_break),
            "GBIF returned 2 accepted records named 'Drosophila' (genus)."
            f" Using key {DROSOPHILA_KEY} 'Drosophila Fallén, 1823'"
            " (2427 descendants); ignoring"
            f" {DROSOPHILA_EMPTY_KEY} 'Drosophila Fallen-Nominotypical'"
            " (0 descendants).")

    def test_opposite_order_gives_same_record(
        self, mock_suggest, mock_name_usage, mock_cache_get,
    ):
        self._setup(
            mock_suggest, mock_name_usage,
            [DROSOPHILA_KEY, DROSOPHILA_EMPTY_KEY])
        taxon = RelatedTaxaGBIF('Drosophila')
        self.assertEqual(taxon.key, DROSOPHILA_KEY)
        self.assertEqual(
            taxon.tie_break['rejected'][0][0], DROSOPHILA_EMPTY_KEY)

    def test_single_record_has_no_tie_break(
        self, mock_suggest, mock_name_usage, mock_cache_get,
    ):
        self._setup(mock_suggest, mock_name_usage, [DROSOPHILA_KEY])
        with patch(
            'src.gbif.relatives.api.get_col_taxon_id',
            return_value='BXWZ6',
        ) as mock_taxon_id:
            taxon = RelatedTaxaGBIF('Drosophila')
        self.assertEqual(taxon.key, DROSOPHILA_KEY)
        self.assertIsNone(taxon.tie_break)
        mock_taxon_id.assert_called_once_with(DROSOPHILA_KEY)
        mock_name_usage.assert_not_called()

    def test_same_name_different_rank_is_not_a_tie(
        self, mock_suggest, mock_name_usage, mock_cache_get,
    ):
        self._setup(
            mock_suggest, mock_name_usage,
            [DROSOPHILA_EMPTY_KEY, DROSOPHILA_KEY])
        for rank in ('SUBGENUS', 'SPECIES'):
            with self.subTest(rank=rank):
                mock_suggest.return_value[1]['rank'] = rank
                mock_name_usage.reset_mock()
                with patch(
                    'src.gbif.relatives.api.get_col_taxon_id',
                    return_value='87FQG',
                ):
                    taxon = RelatedTaxaGBIF('Drosophila')
                self.assertEqual(taxon.key, DROSOPHILA_EMPTY_KEY)
                self.assertIsNone(taxon.tie_break)
                mock_name_usage.assert_not_called()

    def _setup_bruchophagus(
        self, mock_suggest, mock_name_usage, suggest_keys,
    ):
        """Mock suggest in the given key order; usage returns the accepted."""
        mock_suggest.__name__ = 'name_suggest'
        mock_suggest.return_value = [
            dict(BRUCHOPHAGUS_SUGGEST[key]) for key in suggest_keys
        ]
        mock_name_usage.__name__ = 'name_usage'
        mock_name_usage.side_effect = (
            lambda key, **kw: dict(BRUCHOPHAGUS_USAGE))

    def test_synonym_then_its_accepted_record_is_not_a_tie(
        self, mock_suggest, mock_name_usage, mock_cache_get,
    ):
        self._setup_bruchophagus(
            mock_suggest, mock_name_usage,
            [BRUCHOPHAGUS_SYNONYM_KEY, BRUCHOPHAGUS_KEY])
        taxon = RelatedTaxaGBIF('Bruchophagus abnormis')
        self.assertEqual(taxon.key, BRUCHOPHAGUS_KEY)
        self.assertIsNone(taxon.tie_break)
        self.assertEqual(taxon.from_synonym, 'Bruchophagus abnormis')
        mock_name_usage.assert_called_once()

    def test_accepted_then_its_synonym_is_not_a_tie(
        self, mock_suggest, mock_name_usage, mock_cache_get,
    ):
        self._setup_bruchophagus(
            mock_suggest, mock_name_usage,
            [BRUCHOPHAGUS_KEY, BRUCHOPHAGUS_SYNONYM_KEY])
        with patch(
            'src.gbif.relatives.api.get_col_taxon_id',
            return_value='5WSPP',
        ):
            taxon = RelatedTaxaGBIF('Bruchophagus abnormis')
        self.assertEqual(taxon.key, BRUCHOPHAGUS_KEY)
        self.assertIsNone(taxon.tie_break)
        self.assertIsNone(taxon.from_synonym)
        mock_name_usage.assert_not_called()

    def test_repeated_key_with_a_real_tie_is_listed_once(
        self, mock_suggest, mock_name_usage, mock_cache_get,
    ):
        self._setup(
            mock_suggest, mock_name_usage,
            [DROSOPHILA_EMPTY_KEY, DROSOPHILA_KEY, DROSOPHILA_KEY])
        taxon = RelatedTaxaGBIF('Drosophila')
        self.assertEqual(taxon.key, DROSOPHILA_KEY)
        self.assertEqual(
            taxon.tie_break['rejected'],
            [(DROSOPHILA_EMPTY_KEY, 'Drosophila Fallen-Nominotypical')])
        self.assertEqual(mock_name_usage.call_count, 2)
        self.assertTrue(
            tie_break_message(taxon.tie_break).startswith(
                "GBIF returned 2 accepted records named 'Drosophila'"))


class TestBreakTie(unittest.TestCase):
    """Each tie-break signal works on its own, in priority order."""

    def test_most_descendants_preferred(self):
        """A stray duplicate genus loses to the one holding the species.

        COL has two accepted 'Vitivirus' genera without authorship or
        publishedIn: 338017727 (1 descendant) and 338017750 (22).
        """
        stray = _record(key=338017727, canonicalName='Vitivirus',
                        numDescendants=1)
        real = _record(key=338017750, canonicalName='Vitivirus',
                       numDescendants=22)
        self.assertIs(_break_tie([stray, real]), real)
        self.assertIs(_break_tie([real, stray]), real)

    def test_descendants_outrank_other_signals(self):
        well_formed = _record(key=1, authorship='Smith, 1900',
                              publishedIn='X', numDescendants=0)
        populous = _record(key=2, authorship='Smith-Nominotypical',
                           numDescendants=5)
        missing = _record(key=3, authorship='Smith, 1900', publishedIn='X')
        self.assertIs(_break_tie([well_formed, populous]), populous)
        # Missing counts as 0, so the other signals decide
        self.assertIs(_break_tie([missing, well_formed]), missing)

    def test_message_singular_descendant(self):
        message = tie_break_message({
            'chosen': (2, 'Vitivirus'),
            'rejected': [(1, 'Vitivirus')],
            'name': 'Vitivirus',
            'rank': 'GENUS',
            'descendants': {2: 22, 1: 1},
        })
        self.assertIn("Using key 2 'Vitivirus' (22 descendants)", message)
        self.assertIn("ignoring 1 'Vitivirus' (1 descendant).", message)

    def test_nominotypical_marker_rejected(self):
        a = _record(key=1, scientificName='Taxon Nominotypical, 1900')
        b = _record(key=2, scientificName='Taxon')
        self.assertIs(_break_tie([a, b]), b)

    def test_nominotypical_marker_in_authorship_rejected(self):
        a = _record(key=1, authorship='Smith-NOMINOTYPICAL')
        b = _record(key=2, authorship='Smith')
        self.assertIs(_break_tie([a, b]), b)

    def test_authorship_with_year_preferred(self):
        for authorship in ('Fallén, 1823', '(Linnaeus, 1758)'):
            with self.subTest(authorship=authorship):
                a = _record(key=1, authorship='Fallen')
                b = _record(key=2, authorship=authorship)
                self.assertIs(_break_tie([a, b]), b)

    def test_authorship_year_from_scientific_name(self):
        """suggest has no `authorship`, so derive it from scientificName."""
        a = _record(key=1, scientificName='Taxon Smith')
        b = _record(key=2, scientificName='Taxon Smith, 1900')
        self.assertIs(_break_tie([a, b]), b)

    def test_published_in_preferred(self):
        a = _record(key=1, publishedIn='')
        b = _record(key=2, publishedIn='Smith (1900) Journal.')
        self.assertIs(_break_tie([a, b]), b)

    def test_falls_back_to_suggest_order(self):
        a = _record(key=1, authorship='Smith, 1900')
        b = _record(key=2, authorship='Jones, 1901')
        self.assertIs(_break_tie([a, b]), a)
        self.assertIs(_break_tie([b, a]), b)

    def test_signal_priority(self):
        """Nominotypical outranks year, which outranks publishedIn."""
        nominotypical = _record(
            key=1, authorship='Nominotypical, 1900', publishedIn='X')
        no_year = _record(key=2, authorship='Smith', publishedIn='X')
        year = _record(key=3, authorship='Smith, 1900')
        self.assertIs(_break_tie([nominotypical, no_year]), no_year)
        self.assertIs(_break_tie([no_year, year]), year)
