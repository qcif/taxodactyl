"""Test that P3 writes Flag 7 (preliminary ID match) and no match file."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from scripts import p3_assign_taxonomy
from src.utils.config import Config

PMI_FLAG_FILENAME = '7.flag'
REMOVED_PMI_MATCH_FILENAME = 'preliminary_id_match.csv'
PRELIMINARY_ID = 'bruchophagus'
TAXONOMY_WITH_PMI = {
    'kingdom': 'Metazoa',
    'phylum': 'Arthropoda',
    'class': 'Insecta',
    'order': 'Hymenoptera',
    'family': 'Eurytomidae',
    'genus': 'Bruchophagus',
    'species': 'Bruchophagus roddi',
}
TAXONOMY_WITHOUT_PMI = {
    'kingdom': 'Metazoa',
    'phylum': 'Arthropoda',
    'class': 'Insecta',
    'order': 'Hymenoptera',
    'family': 'Pteromalidae',
    'genus': 'Pteromalus',
    'species': 'Pteromalus puparum',
}


class TestWritePmiFlag(unittest.TestCase):
    """Flag 7 is written as A, B or NA, and no match CSV is created."""

    def setUp(self):
        self.query_dir = Path(tempfile.mkdtemp())
        patcher = mock.patch.object(
            p3_assign_taxonomy.config,
            'get_pmi_for_query',
            return_value=PRELIMINARY_ID,
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        for path in self.query_dir.iterdir():
            path.unlink()
        self.query_dir.rmdir()

    def _read_flag_values(self) -> list[str]:
        """Return the values recorded in the query's Flag 7 file."""
        with (self.query_dir / PMI_FLAG_FILENAME).open() as f:
            return [flag['value'] for flag in json.load(f)]

    def _assert_no_match_csv(self):
        self.assertFalse(
            (self.query_dir / REMOVED_PMI_MATCH_FILENAME).exists())

    def test_match_in_different_case_writes_7a(self):
        p3_assign_taxonomy._write_pmi_flag(
            {'taxonomy': TAXONOMY_WITH_PMI},
            self.query_dir,
        )
        self.assertEqual(self._read_flag_values(), ['A'])
        self._assert_no_match_csv()

    def test_no_match_writes_7b(self):
        p3_assign_taxonomy._write_pmi_flag(
            {'taxonomy': TAXONOMY_WITHOUT_PMI},
            self.query_dir,
        )
        self.assertEqual(self._read_flag_values(), ['B'])
        self._assert_no_match_csv()

    def test_no_taxonomic_identity_writes_7na(self):
        p3_assign_taxonomy._write_pmi_flag(None, self.query_dir)
        self.assertEqual(self._read_flag_values(), ['NA'])
        self._assert_no_match_csv()


class TestRemovedPmiMatchConfigKey(unittest.TestCase):
    """A user config that still sets pmi_match_csv is accepted."""

    def setUp(self):
        self.saved_singleton = (Config._instance, Config._initialized)
        Config._instance = None
        Config._initialized = False
        self.temp_dir = Path(tempfile.mkdtemp())
        self.config_path = self.temp_dir / 'config.yml'
        with self.config_path.open('w') as f:
            yaml.dump({'pmi_match_csv': 'x.csv'}, f)

    def tearDown(self):
        Config._instance, Config._initialized = self.saved_singleton
        self.config_path.unlink()
        self.temp_dir.rmdir()

    def test_config_with_removed_key_loads(self):
        argv = ['test_script', '-c', str(self.config_path)]
        with mock.patch('sys.argv', argv):
            config = Config()
        self.assertFalse(hasattr(config, 'pmi_match_csv'))


if __name__ == '__main__':
    unittest.main()
