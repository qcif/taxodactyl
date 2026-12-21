"""Test the report's grade and coverage badge filters."""

import unittest

from src.report.filters.score_badges import (
    coverage_bs_class,
    grade_bs_class,
    grade_tooltip,
)


class TestScoreBadges(unittest.TestCase):

    def test_coverage_bs_class(self):
        cases = [
            (1.0, "success"),
            (0.9, "success"),
            (0.899, "warning"),
            (0.75, "warning"),
            (0.749, "danger"),
            (0.0, "danger"),
        ]
        for coverage, expected in cases:
            with self.subTest(coverage=coverage):
                self.assertEqual(coverage_bs_class(coverage), expected)

    def test_grade_bs_class(self):
        cases = [
            (100.0, "success"),
            (90.0, "success"),
            (89.9, "warning"),
            (75.0, "warning"),
            (74.9, "danger"),
            (0.0, "danger"),
        ]
        for grade, expected in cases:
            with self.subTest(grade=grade):
                self.assertEqual(grade_bs_class(grade), expected)

    def test_grade_tooltip_reduced(self):
        self.assertEqual(
            grade_tooltip(0.99, 50),
            "Identity 99.0%, reduced because the longest continuous"
            " alignment is 50 nt (no reduction at 500 nt or more)",
        )

    def test_grade_tooltip_not_reduced(self):
        self.assertEqual(
            grade_tooltip(0.99, 620),
            "Identity 99.0%, not reduced: the longest continuous"
            " alignment is 620 nt",
        )

    def test_grade_tooltip_at_full_length(self):
        self.assertEqual(
            grade_tooltip(1.0, 500),
            "Identity 100.0%, not reduced: the longest continuous"
            " alignment is 500 nt",
        )


if __name__ == '__main__':
    unittest.main()
