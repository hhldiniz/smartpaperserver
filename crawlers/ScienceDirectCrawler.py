# -*- coding: utf-8 -*-

from crawlers.Crawler import Crawler


class ScienceDirectCrawler(Crawler):
    tags = {"html_tag": "a", "article_names": {"class": "result-list-title-link"}, "article_content": None,
            "article_link": "result-list-title-link"}

    def __init__(self):
        super().__init__("https://www.sciencedirect.com/search?"
                         "qs={{main_key}}"
                         "&authors={{authors}}"
                         "&pub={{publisher}}"
                         "&volume={{volume}}"
                         "&issue={{issue}}"
                         "&page={{page}}"
                         "&origin=home"
                         "&zone=qSearch")

    def set_authors(self, new_authors):
        self._fill_placeholder("authors", new_authors)

    def set_publisher(self, new_publisher):
        self._fill_placeholder("publisher", new_publisher)
