"""Test the genus choices offered by the report's conclusion override."""

import logging
import unittest

from src.report import report

logging.disable(logging.CRITICAL)


class TestCandidateGenera(unittest.TestCase):

    def test_genus_from_taxonomy(self):
        """The hit's taxonomic genus is used, not the species name."""
        candidates = [{'accession': 'A1', 'species': 'Oldname bus'}]
        taxonomy = {'A1': {'genus': 'Newname', 'species': 'Oldname bus'}}
        self.assertEqual(
            report._get_candidate_genera(candidates, taxonomy),
            ['Newname'],
        )

    def test_fallback_to_species_name(self):
        """Without a genus, the first word of the species name is used."""
        candidates = [
            {'accession': 'A1', 'species': 'Alpha one'},
            {'accession': 'A2', 'species': 'Beta two'},
            {'accession': 'A3', 'species': 'Gamma three'},
        ]
        taxonomy = {
            'A1': None,
            'A2': {'genus': '', 'species': 'Beta two'},
        }
        self.assertEqual(
            report._get_candidate_genera(candidates, taxonomy),
            ['Alpha', 'Beta', 'Gamma'],
        )

    def test_distinct_in_first_appearance_order(self):
        """Each genus is listed once, where it first appears."""
        candidates = [
            {'accession': 'A1', 'species': 'Zeta one'},
            {'accession': 'A2', 'species': 'Alpha two'},
            {'accession': 'A3', 'species': 'Zeta three'},
            {'accession': 'A4', 'species': 'Alpha four'},
        ]
        taxonomy = {
            'A1': {'genus': 'Zeta'},
            'A2': {'genus': 'Alpha'},
            'A4': {'genus': 'Alpha'},
        }
        self.assertEqual(
            report._get_candidate_genera(candidates, taxonomy),
            ['Zeta', 'Alpha'],
        )

    def test_no_candidates(self):
        """No candidates gives no genera."""
        self.assertEqual(report._get_candidate_genera([], {}), [])


if __name__ == '__main__':
    unittest.main()
