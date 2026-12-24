"""Test the report's grade and coverage badge filters."""

import unittest

from src.report.filters.score_badges import (
    coverage_bs_class,
    grade_colour,
    grade_colour_scale,
)

# 1 - ln(1 + (100 - grade) / 5) / ln(6), worked by hand
EXPECTED_GRADE_SCALE = [
    (100.0, 1.0),
    (99.0, 0.89824),
    (90.0, 0.38685),
    (80.0, 0.10176),
    (75.0, 0.0),
]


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

    def test_grade_colour_scale(self):
        for grade, expected in EXPECTED_GRADE_SCALE:
            with self.subTest(grade=grade):
                self.assertAlmostEqual(
                    grade_colour_scale(grade),
                    expected,
                    places=4,
                )

    def test_grade_colour_scale_is_clamped(self):
        self.assertEqual(grade_colour_scale(50.0), 0.0)
        self.assertEqual(grade_colour_scale(0.0), 0.0)
        self.assertEqual(grade_colour_scale(101.0), 1.0)

    def test_grade_colour(self):
        cases = [
            (100.0, "hsl(120, 75%, 80%)"),
            (99.0, "hsl(108, 75%, 80%)"),
            (90.0, "hsl(46, 75%, 80%)"),
            (80.0, "hsl(12, 75%, 80%)"),
            (75.0, "hsl(0, 75%, 80%)"),
            (40.0, "hsl(0, 75%, 80%)"),
        ]
        for grade, expected in cases:
            with self.subTest(grade=grade):
                self.assertEqual(grade_colour(grade), expected)


if __name__ == '__main__':
    unittest.main()
