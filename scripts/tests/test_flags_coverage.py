"""Test the roll-up of DB coverage flags 5.* into flag 5."""

import logging
import tempfile
import unittest
from pathlib import Path

from src.utils.config import Config
from src.utils.flags import FLAGS, Flag

logging.disable(logging.CRITICAL)

config = Config()
TAXON = 'Pandoravirus'
CSV_NO_LOCUS = 'taxon,locus\nPandoravirus,NA\n'
CSV_LOCUS = 'taxon,locus\nPandoravirus,COI\n'
ERROR_OUTCOME = 'The analysis could not be completed due to errors'


class FlagRollupTestCase(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)
        self.original = (
            config.output_dir,
            config.inputs.coverage_taxa_csv,
        )
        config.output_dir = self.out
        config.inputs.coverage_taxa_csv = self.out / 'coverage.csv'
        self.addCleanup(self._restore)

    def _reset_cache(self):
        config.__dict__.pop('coverage_rows', None)
        config.__dict__.pop('metadata', None)

    def _restore(self):
        config.output_dir, config.inputs.coverage_taxa_csv = self.original
        self._reset_cache()

    def _roll_up(self, csv_text, value_51, value_52, value_53):
        (self.out / 'coverage.csv').write_text(csv_text)
        self._reset_cache()
        query_dir = config.get_query_dir(0)
        for flag_id, value in (
            (FLAGS.DB_COVERAGE_TARGET, value_51),
            (FLAGS.DB_COVERAGE_RELATED, value_52),
            (FLAGS.DB_COVERAGE_RELATED_COUNTRY, value_53),
        ):
            Flag.write(
                query_dir, flag_id, value, target=TAXON, target_type='pmi')
        return Flag.read(query_dir)['5']['pmi'][TAXON]

    def assert_error_warning(self, flag):
        """Assert that flag is the summary 5ERR warning."""
        self.assertEqual(flag.flag_id, FLAGS.DB_COVERAGE_ALL)
        self.assertEqual(flag.value, FLAGS.ERROR)
        self.assertEqual(flag.level, 2)
        self.assertEqual(flag.bs_class, 'warning')
        self.assertEqual(flag.outcome, ERROR_OUTCOME)

    def test_all_errors_without_locus_is_a_warning(self):
        flag = self._roll_up(CSV_NO_LOCUS, 'ERR', 'ERR', 'ERR')
        self.assert_error_warning(flag)

    def test_all_errors_with_locus_is_a_warning(self):
        flag = self._roll_up(CSV_LOCUS, 'ERR', 'ERR', 'ERR')
        self.assert_error_warning(flag)

    def test_success_with_related_errors_is_a_warning(self):
        flag = self._roll_up(CSV_LOCUS, 'A', 'ERR', 'ERR')
        self.assert_error_warning(flag)

    def test_error_outranks_danger(self):
        flag = self._roll_up(CSV_LOCUS, 'C', 'ERR', 'A')
        self.assert_error_warning(flag)

    def test_error_outranks_not_assessed(self):
        flag = self._roll_up(CSV_LOCUS, 'A', 'ERR', 'NA')
        self.assert_error_warning(flag)

    def test_success_without_locus_is_still_a_warning(self):
        flag = self._roll_up(CSV_NO_LOCUS, 'A', 'A', 'A')
        self.assertEqual(flag.flag_id, FLAGS.DB_COVERAGE_ALL)
        self.assertEqual(flag.value, FLAGS.B)
        self.assertEqual(flag.bs_class, 'warning')

    def test_not_assessed_without_locus_is_na(self):
        # All 5.* NA (e.g. a kingdom target) is not a "no locus" warning
        flag = self._roll_up(CSV_NO_LOCUS, 'NA', 'NA', 'NA')
        self.assertEqual(flag.value, FLAGS.NA)
        self.assertEqual(flag.level, 0)
        self.assertEqual(flag.bs_class, 'secondary')

    def test_not_assessed_with_locus_is_na(self):
        flag = self._roll_up(CSV_LOCUS, 'NA', 'NA', 'NA')
        self.assertEqual(flag.value, FLAGS.NA)
        self.assertEqual(flag.bs_class, 'secondary')

    def test_partly_na_without_locus_is_still_a_warning(self):
        # e.g. 5.3 NA because no country was given
        flag = self._roll_up(CSV_NO_LOCUS, 'A', 'A', 'NA')
        self.assertEqual(flag.flag_id, FLAGS.DB_COVERAGE_ALL)
        self.assertEqual(flag.value, FLAGS.B)


if __name__ == '__main__':
    unittest.main()
