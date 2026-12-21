"""Context selection boundaries and hit/FASTA association regressions."""

import copy
import json
import tempfile
from types import SimpleNamespace
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml
from scripts import p1_parse_blast as p1
from Bio import SeqIO
from Bio.Blast import NCBIXML
from scripts.src.blast.parse_xml import parse_blast_xml, select_blast_hits
from src.report import report
from src.utils.config.schema import ConfigSchema
from src.utils.config.mappings import PARAMS

XML = Path(__file__).parent / 'test-data/one_output.xml'


class TestBlastContext(unittest.TestCase):
    def test_hit_filename_defaults(self):
        """Check that the YAML and schema name distinct hit files."""
        defaults = yaml.safe_load(
            (Path(__file__).parents[1] / 'config/default.yml').read_text()
        )
        expected = {
            'all_hits_json': 'all_hits.json',
            'bold_hits_json': 'all_hits.json',
            'bold_hits_fasta': 'all_hits.fasta',
            'report_hits_json': 'report_hits.json',
            'hits_json': 'filtered_hits.json',
            'hits_fasta': 'filtered_hits.fasta',
        }
        for key, filename in expected.items():
            with self.subTest(key=key):
                self.assertEqual(defaults[key], filename)
                self.assertEqual(
                    ConfigSchema.model_fields[key].default, filename
                )
        self.assertNotIn('all_xml_hits_json', defaults)
        self.assertNotIn('all_xml_hits_json', ConfigSchema.model_fields)

    @classmethod
    def setUpClass(cls):
        """Read one real alignment as a template."""
        with XML.open() as handle:
            cls.record = next(NCBIXML.parse(handle))

    def parse(self, identities, cap=2000, threshold=0.935):
        """Parse a controlled set of alignments and check immutability."""
        record = copy.deepcopy(self.record)
        template = record.alignments[0]
        record.alignments = []
        for i, identity in enumerate(identities):
            hit = copy.deepcopy(template)
            hit.accession = str(i)
            hit.hsps = hit.hsps[:1]
            hit.hsps[0].align_length = 10000
            hit.hsps[0].identities = round(identity * 10000)
            hit.hsps[0].sbjct = 'A' + 'C' * (i % 7)
            record.alignments.append(hit)
        with patch(
            'scripts.src.blast.parse_xml.NCBIXML.parse',
            return_value=[record],
        ):
            complete, sequences = parse_blast_xml(XML)
            before = copy.deepcopy(complete)
            selected = select_blast_hits(
                complete, sequences, cap, threshold
            )
            self.assertEqual(complete, before)
            self.assertEqual(len(complete[0]['hits']), len(identities))
            return selected

    def test_downstream_readers(self):
        """Verify explicit mode selection and no complete-file fallback."""
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for bold, stem in [(True, 'all_hits'), (False, 'filtered_hits')]:
                (folder / f'{stem}.json').write_text(json.dumps([stem]))
                (folder / f'{stem}.fasta').write_text(f'>{stem}\nACTG\n')
                self.assertEqual(
                    p1.config.read_hits_json(folder, bold=bold), [stem]
                )
                records = p1.config.read_hits_fasta(folder, bold=bold)
                self.assertEqual([r.id for r in records], [stem])
            with self.assertRaises(FileNotFoundError):
                p1.config.read_report_hits_json(folder)
            (folder / 'report_hits.json').write_text('["report"]')
            self.assertEqual(
                p1.config.read_report_hits_json(folder), ['report']
            )
            (folder / 'filtered_hits.json').unlink()
            with self.assertRaises(FileNotFoundError):
                p1.config.read_hits_json(folder)

    def test_blast_rank_in_report(self):
        """Show a longer BLAST match before a short perfect match."""
        template = report._get_j2_env().get_template(
            'components/results/1a-blast-hits-modal.html'
        )
        hits = [
            dict(accession='LONG', identity=0.99, query_coverage=1),
            dict(accession='SHORT', identity=1, query_coverage=0.1),
        ]
        for hit in hits:
            hit.update(
                e_value=0, bitscore=100,
                alignment_length=int(100 * hit['query_coverage']),
            )
        html = template.render(hits=hits, hits_taxonomy={}, config=p1.config)
        self.assertIn('BLAST rank', html)
        self.assertRegex(html, r'<table[^>]*\bsortable\b')
        for index, hit in enumerate(hits):
            row = html.split(f'id="blast-hit-{index}"')[1].split('</tr>')[0]
            self.assertIn(f'onclick="showBlastHit({index});"', row)
            self.assertIn(f'>{index + 1}</td>', row)
            self.assertIn(f'nuccore/{hit["accession"]}"', row)

    def test_boundaries(self):
        """Check partial, full and capped blocks."""
        cases = [
            ([], 0),
            ([0.9] * 37, 37),
            ([0.9] * 2000, 500),
            ([0.935] * 2000, 500),
            ([0.94] * 600 + [0.93] * 600, 1000),
            ([0.94] * 80 + [0.93] * 1920, 500),
            ([0.94] * 1200 + [0.93] * 800, 1500),
            ([0.94] * 2000, 2000),
            ([0.94] * 750, 750),
        ]
        for identities, expected in cases:
            with self.subTest(expected=expected, size=len(identities)):
                hits, fastas = self.parse(identities)
                self.assertEqual(len(hits[0]['hits']), expected)
                self.assertEqual(len(fastas[0]), expected)
        for cap in [1, 300, 750, 2500]:
            hits, _ = self.parse([0.99] * 2600, cap)
            self.assertEqual(len(hits[0]['hits']), cap)
        hits, _ = self.parse([0.9] * 2600, 2500)
        self.assertEqual(len(hits[0]['hits']), 500)

    def test_blocks_follow_blast_order(self):
        """Cut blocks in XML order and stop on the lowest selected identity."""
        cases = [
            ([0.9] * 500 + [1.0] * 1500, range(500)),
            ([0.99] * 499 + [0.9] + [1.0] * 1500, range(500)),
            ([0.99] * 700 + [0.9] + [0.99] * 1299, range(1000)),
        ]
        for identities, expected in cases:
            with self.subTest(expected=len(expected)):
                hits, fastas = self.parse(identities)
                self.assertEqual(
                    sorted(int(h['accession']) for h in hits[0]['hits']),
                    list(expected),
                )
                self.assertEqual(
                    [r.id for r in fastas[0]], [str(i) for i in expected]
                )

    def test_stable_sort_and_fasta_membership(self):
        """Verify tie order and original FASTA order."""
        hits, fastas = self.parse([0.9, 0.99, 0.98, 0.99], 3)
        self.assertEqual(
            [h['accession'] for h in hits[0]['hits']], ['1', '2', '0']
        )
        self.assertEqual([r.id for r in fastas[0]], ['0', '1', '2'])
        self.assertEqual(
            [str(r.seq) for r in fastas[0]], ['A', 'AC', 'ACC']
        )
        hits, fastas = self.parse([0.9, 0.99, 0.98, 0.99], 4)
        self.assertEqual(
            [h['accession'] for h in hits[0]['hits']], ['1', '3', '2', '0']
        )
        self.assertEqual([r.id for r in fastas[0]], ['0', '1', '2', '3'])

    def test_configurable_threshold_and_rounding(self):
        """Stop using rounded identity at the configured threshold."""
        for threshold, expected in [
            (0, 1000),
            (1, 500),
            (0.95, 500),
            (0.935, 1000),
        ]:
            hits, _ = self.parse([0.94] * 1000, threshold=threshold)
            self.assertEqual(len(hits[0]['hits']), expected)
        hits, _ = self.parse([0.9354] * 1000)
        self.assertEqual(len(hits[0]['hits']), 500)
        hits, _ = self.parse([0.9356] * 1000)
        self.assertEqual(len(hits[0]['hits']), 1000)

    def test_multiple_queries_repeated_accessions_and_hsps(self):
        """Keep positional associations and weight all HSPs."""
        record = copy.deepcopy(self.record)
        first = copy.deepcopy(record.alignments[0])
        second = copy.deepcopy(first)
        first.accession = second.accession = 'repeated'
        first.hsps = [
            copy.deepcopy(first.hsps[0]),
            copy.deepcopy(first.hsps[0]),
        ]
        for hsp, identities, length in zip(
            first.hsps, [100, 180], [100, 200]
        ):
            hsp.identities, hsp.align_length = identities, length
        first.hsps[-1].sbjct = 'AC'
        second.hsps = [second.hsps[0]]
        second.hsps[0].identities, second.hsps[0].align_length = 99, 100
        second.hsps[0].sbjct = 'GT'
        record.alignments = [first, second]
        empty = copy.deepcopy(record)
        empty.alignments = []
        with patch(
            'scripts.src.blast.parse_xml.NCBIXML.parse',
            return_value=[record, empty],
        ):
            hits, fastas = select_blast_hits(*parse_blast_xml(XML), 1)
        self.assertEqual(hits[0]['hits'][0]['identity'], 0.933)
        self.assertEqual(str(fastas[0][0].seq), 'AC')
        with patch(
            'scripts.src.blast.parse_xml.NCBIXML.parse',
            return_value=[record, empty],
        ):
            hits, fastas = select_blast_hits(*parse_blast_xml(XML), 2)
        self.assertEqual(
            [h['identity'] for h in hits[0]['hits']], [0.99, 0.933]
        )
        self.assertEqual([str(r.seq) for r in fastas[0]], ['AC', 'GT'])
        self.assertEqual(hits[1]['hits'], [])
        self.assertEqual(fastas[1], [])
        record.alignments = [copy.deepcopy(first) for _ in range(600)]
        with patch(
            'scripts.src.blast.parse_xml.NCBIXML.parse',
            return_value=[record],
        ):
            hits, _ = select_blast_hits(*parse_blast_xml(XML))
        self.assertEqual(
            len(hits[0]['hits']), 500
        )  # Aggregate .933, first HSP 1.0
        self.assertEqual(len(hits[0]['hits'][0]['hsps']), 2)

    def test_invalid_settings_all_paths(self):
        """Reject invalid values and preserve an independent zero."""
        for name, invalid in [
            ('blast_max_target_seqs', [0, -1, 1.5, '1.5', True]),
            (
                'blast_context_min_identity',
                [-0.1, 1.1, float('nan'), float('inf'), True],
            ),
        ]:
            for value in invalid:
                with self.subTest(name=name, value=value):
                    with self.assertRaises(ValueError):
                        ConfigSchema(**{name: value})
                    with self.assertRaises(ValueError):
                        PARAMS[name].cast(value)
                    with self.assertRaises(ValueError):
                        select_blast_hits(
                            [],
                            [],
                            **{
                                (
                                    'max_target_seqs'
                                    if name.endswith('seqs')
                                    else 'stopping_identity'
                                ): value
                            },
                        )
        settings = ConfigSchema(
            blast_context_min_identity=0,
            criteria={'alignment_min_identity': 0.98},
        )
        self.assertEqual(settings.blast_context_min_identity, 0)
        self.assertEqual(settings.criteria.alignment_min_identity, 0.98)

    def test_p1_writes_complete_json_first(self):
        """Inspect complete JSON before selection and verify the outputs."""
        record = copy.deepcopy(self.record)
        first = copy.deepcopy(record.alignments[0])
        second = copy.deepcopy(first)
        first.accession = second.accession = "repeated"
        first.hsps = [first.hsps[0]]
        second.hsps = [second.hsps[0]]
        first.hsps[0].identities, first.hsps[0].align_length = 90, 100
        second.hsps[0].identities, second.hsps[0].align_length = 99, 100
        first.hsps[0].sbjct, second.hsps[0].sbjct = "AC", "GT"
        third = copy.deepcopy(first)
        third.accession = "excluded"
        third.hsps[0].identities = 80
        record.alignments = [first, second, third]
        empty = copy.deepcopy(record)
        empty.alignments = []
        with patch(
            'scripts.src.blast.parse_xml.NCBIXML.parse',
            return_value=[record, empty],
        ):
            complete, sequences = parse_blast_xml(XML)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def query_dir(i, title=None):
                """Return the temporary directory for this query."""
                path = root / f"query_{i}"
                path.mkdir(exist_ok=True)
                return path

            config = SimpleNamespace(
                output_dir=root,
                report_hits_json="report_hits.json",
                hits_json="filtered_hits.json",
                hits_fasta="filtered_hits.fasta",
                all_hits_json="all_hits.json",
                accessions_filename="accessions.txt",
                blast_max_target_seqs=1,
                blast_context_min_identity=0.935,
                update_from_args=lambda args: None,
                create_query_dir=query_dir,
                get_query_dir=query_dir,
            )
            args = SimpleNamespace(blast_xml_path=XML)
            original_json = None
            real_select = p1.select_blast_hits

            def select_after_write(*args):
                """Check serialization before running the actual selector."""
                self.assertEqual(
                    json.loads(
                        (query_dir(0) / 'all_hits.json').read_text()
                    ),
                    complete[0],
                )
                return real_select(*args)

            with patch.object(p1, 'config', config), patch.object(
                p1, '_parse_args', return_value=args
            ), patch.object(
                p1, 'parse_blast_xml', return_value=(complete, sequences)
            ), patch.object(
                p1, 'select_blast_hits', side_effect=select_after_write
            ):
                for name in (config.hits_json, config.all_hits_json):
                    config.report_hits_json = name
                    with self.assertRaisesRegex(ValueError, 'must differ'):
                        p1.main()
                config.report_hits_json = 'report_hits.json'
                for cap, threshold in [(1, 0.935), (2, 0), (3, 1)]:
                    config.blast_max_target_seqs = cap
                    config.blast_context_min_identity = threshold
                    p1.main()
                    full = (query_dir(0) / 'all_hits.json').read_bytes()
                    if original_json is None:
                        original_json = full
                    self.assertEqual(full, original_json)
                    selected = json.loads(
                        (query_dir(0) / 'filtered_hits.json').read_text()
                    )['hits']
                    report = json.loads(
                        (query_dir(0) / 'report_hits.json').read_text()
                    )
                    self.assertEqual(
                        report['hits'],
                        [complete[0]['hits'][r] for r in [1, 0, 2][:cap]],
                    )
                    selected_ranks = {1: [1], 2: [0, 1], 3: [0, 1, 2]}
                    self.assertEqual(
                        selected,
                        [complete[0]['hits'][r] for r in selected_ranks[cap]],
                    )
                    with (
                        query_dir(0) / 'filtered_hits.fasta'
                    ).open() as handle:
                        fasta = list(SeqIO.parse(handle, 'fasta'))
                    expected_sequences = {
                        1: ['AC'],
                        2: ['AC', 'GT'],
                        3: ['AC', 'GT', 'AC'],
                    }
                    self.assertEqual(
                        [str(rec.seq) for rec in fasta],
                        expected_sequences[cap],
                    )
                    self.assertEqual(
                        set(
                            (root / 'accessions.txt')
                            .read_text()
                            .splitlines()
                        ),
                        {hit['accession'] for hit in selected},
                    )
                    self.assertEqual(
                        (query_dir(1) / 'filtered_hits.fasta').read_bytes(),
                        b'',
                    )
                    self.assertEqual(
                        json.loads(
                            (query_dir(1) / 'all_hits.json').read_text()
                        )['hits'],
                        [],
                    )
                    self.assertEqual(
                        {file.name for file in query_dir(0).iterdir()},
                        {
                            'all_hits.json',
                            'filtered_hits.json',
                            'report_hits.json',
                            'filtered_hits.fasta',
                        },
                    )
