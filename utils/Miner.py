import numpy
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer


class Miner:
    def __init__(self, n_groups=8, data=None, dtype=object, categories=None):
        if categories is None:
            categories = []
        if data is None:
            data = []
        self.__n_groups = n_groups
        self.__categories = categories
        self.__data = numpy.array(data, dtype=dtype)

    def __get_features(self):
        try:
            return self.__data.astype(float).reshape(-1, 1)
        except ValueError:
            # KMeans only works on numbers, so text is represented by its character n-grams.
            return TfidfVectorizer(analyzer="char_wb", ngram_range=(1, 3)).fit_transform(self.__data)

    def mine(self):
        n_clusters = min(self.__n_groups, len(self.__data))
        return KMeans(n_clusters, random_state=170).fit(self.__get_features())
