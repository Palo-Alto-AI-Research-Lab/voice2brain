import contextlib
import io
import unittest

from _brain import BrainCase, ingest, search


def quiet_ingest(text):
    with contextlib.redirect_stdout(io.StringIO()):
        return ingest.ingest(text, "test")


class SearchFtsTest(BrainCase):
    def setUp(self):
        super().setUp()
        self.both = quiet_ingest("pricing audit budget review").stem
        self.one = quiet_ingest("pricing travel weather holiday").stem
        self.none = quiet_ingest("gardening tomatoes compost soil").stem

    def test_all_terms_match_ranks_above_one_term_match(self):
        results = search.search_fts("pricing audit", 5)
        stems = [s for _, s in results]
        self.assertEqual(stems[0], self.both)
        self.assertIn(self.one, stems)
        self.assertGreater(results[0][0], results[1][0])

    def test_note_without_any_term_is_not_returned(self):
        stems = [s for _, s in search.search_fts("pricing audit", 5)]
        self.assertNotIn(self.none, stems)

    def test_punctuation_in_the_query_does_not_crash(self):
        results = search.search_fts('pricing, "audit" (budget)* OR -x:', 5)
        self.assertIsNotNone(results)
        self.assertEqual(results[0][1], self.both)

    def test_query_with_no_words_does_not_raise(self):
        # FTS cannot parse it; the contract is "None, so the ladder falls through"
        self.assertIn(search.search_fts("???", 5), (None, []))

    def test_top_limits_the_number_of_results(self):
        self.assertEqual(len(search.search_fts("pricing", 1)), 1)

    def test_no_index_returns_none(self):
        (self.brain / ".index" / "brain.db").unlink()
        self.assertIsNone(search.search_fts("pricing", 5))


class SearchScanTest(BrainCase):
    def test_works_when_no_index_exists(self):
        self.add_note("2026-08-01-pricing", "pricing pricing audit")
        self.add_note("2026-08-02-travel", "travel and one pricing mention")
        self.add_note("2026-08-03-garden", "tomatoes")
        results = search.search_scan("pricing", 5)
        self.assertEqual([s for _, s in results], ["2026-08-01-pricing", "2026-08-02-travel"])
        self.assertFalse((self.brain / ".index").exists())

    def test_empty_brain_returns_nothing(self):
        self.assertEqual(search.search_scan("pricing", 5), [])

    def test_vector_search_is_skipped_without_an_api_key(self):
        quiet_ingest("pricing audit")
        self.assertIsNone(search.search_vectors("pricing", 5))


if __name__ == "__main__":
    unittest.main()
