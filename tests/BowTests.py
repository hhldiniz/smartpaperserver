import tempfile
import unittest

from exceptions.WrongBowTypeException import WrongBowTypeException
from utils.BagOfWords import BowTypes, Bow


class CompleteBowTest(unittest.TestCase):
    def setUp(self):
        self.bow = Bow(BowTypes.NONE, ["palavra", "palavra2", "palavra3"])

    def test_make_bow(self):
        self.bow.get_words()
        self.assertEqual({"palavra": 0, "palavra2": 0, "palavra3": 0}, self.bow.get_bow())

    def test_count_word(self):
        self.assertEqual([["palavra2 palavra3", 3], ["palavra", 1], ["nada", 0]],
                         self.bow.count(["nada", "palavra", "palavra2 palavra3"]))

    def test_ties_keep_the_original_order(self):
        self.assertEqual(["palavra", "a", "b"], [result for result, _ in self.bow.count(["a", "b", "palavra"])])

    def test_synonyms_count_once_per_word(self):
        bow = Bow(BowTypes.NONE, {"computer": ["machine"]})
        self.assertEqual([["computer machine", 1], ["machine", 1]], bow.count(["computer machine", "machine"]))

    def test_text_of_the_results(self):
        results = [{"title": "nada", "author": "palavra"}, {"title": "palavra", "author": "nada"}]
        self.assertEqual([[results[1], 1], [results[0], 0]], self.bow.count(results, lambda result: result["title"]))

    def test_file_source(self):
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt") as file:
            file.write("maçã banana\nuva\n")
            file.flush()
            bow = Bow(BowTypes.FILE, file.name)
            bow.get_words()
        self.assertEqual({"maçã": 0, "banana": 0, "uva": 0}, bow.get_bow())

    def test_dictionary_source(self):
        bow = Bow(BowTypes.REMOTE, None)
        self.assertEqual([["a software", 1]], bow.count(["a software"]))

    def test_unknown_source(self):
        with self.assertRaises(WrongBowTypeException):
            Bow(None, []).get_words()


if __name__ == '__main__':
    unittest.main()
