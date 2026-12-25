import json
from enum import Enum
from pathlib import Path

from bs4 import Tag

from exceptions.WrongBowTypeException import WrongBowTypeException
from utils.BagOfWordsCountMethod import CountMethod
from utils.Ranking import Ranking

DICTIONARY_PATH = Path(__file__).with_name("dictionary.json")


class Bow(CountMethod):
    def __init__(self, source_type, source):
        self.__source_type = source_type
        self.__source = source
        self.__bow = None
        self.__synonyms = {}

    def get_words(self):
        """Load the words from the source, resetting their counters."""
        if self.__source_type == BowTypes.FILE:
            with open(self.__source, "r", encoding="utf-8") as file:
                words = file.read().split()
        elif self.__source_type == BowTypes.REMOTE:
            with open(DICTIONARY_PATH, encoding="utf-8") as json_file:
                words = json.load(json_file)
        elif self.__source_type == BowTypes.NONE:
            words = self.__source
        else:
            raise WrongBowTypeException("Bow type is not known")
        # A dictionary source maps each word to its synonyms.
        self.__synonyms = words if isinstance(words, dict) else {}
        self.__bow = {word: 0 for word in words}

    def get_bow(self):
        return self.__bow

    def count(self, result_set):
        self.get_words()
        word_count_set = []
        for result in result_set:
            # Only the visible text counts, not the tag names and attributes.
            text = result.get_text(" ") if isinstance(result, Tag) else str(result)
            word_sum = 0
            for word in self.__bow:
                if any(term in text for term in [word, *self.__synonyms.get(word, [])]):
                    self.__bow[word] += 1
                    word_sum += 1
            word_count_set.append(word_sum)
        ranking = Ranking(result_set, word_count_set)
        return ranking.prepare_rank()


class BowTypes(Enum):
    FILE = 1
    REMOTE = 2
    NONE = 3
