from crawlers.Crawler import Crawler


class ScieloCrawler(Crawler):

    tags = {"html_tag": "strong", "article_names": {"class": "title"}, "article_content": None,
            "article_link": [{"class": "line"}, "a"]}

    def __init__(self):
        super().__init__("https://search.scielo.org/?q={{main_key}}&where=ORG")
