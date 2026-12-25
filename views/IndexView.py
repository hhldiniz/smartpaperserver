import json
import logging
from http.client import HTTPException

from flask import request

from crawlers.ScieloCrawler import ScieloCrawler
from crawlers.ScienceDirectCrawler import ScienceDirectCrawler
from models.Article import Article
from modules.Login import get_current_user
from utils.BagOfWords import Bow, BowTypes
from utils.RankingPreprocessor import RankingPreprocessor
from views.BaseView import BaseView

logger = logging.getLogger(__name__)


class IndexView(BaseView):
    # Crawlers and the attributes that identify their results, in the order the client expects.
    SOURCES = ((ScienceDirectCrawler, {"class": "result-item-content"}),
               (ScieloCrawler, {"class": "results"}))

    def __init__(self, template_name):
        super().__init__(template_name, "Index")

    def get(self, **context):
        return super().get(user=get_current_user(), **context)

    @classmethod
    def __search(cls, key, user):
        """Return one list of ranked articles per source, or None if no source could be reached."""
        bow = Bow(BowTypes.NONE,
                  {
                      "framework": [],
                      "technology": [],
                      "computer": ["machine"],
                      "program": ["software"],
                      "IT": ["I.T."],
                      "AI": ["A.I.", "A.I", "artificial intelligence", "Artificial Intelligence"],
                      "OOP": ["Object-Oriented Programming", "object-oriented programming"],
                      "Bugs": ["Bugs"],
                      "DEVOPS": [],
                      "Version Control": ["GIT", "git", "Mercurial", "mercurial", "SVN"],
                      "Firewall": ["firewall", "FIREWALL"],
                      "Cloud": ["Cloud Computing"],
                      "Routers": [],
                      "VM": ["Virtual Machine", "Virtual Machines"],
                      "VPN": ["Virtual Private Network"],
                      "Big Data": ["BD", "big data"],
                      "IDE": [],
                      "apps": ["APP", "App"],
                      "SDK": [],
                      "Web Apps": ["site"],
                      "Database": ["database"]
                  })
        prepared_content = []
        failures = 0
        for crawler_class, result_attributes in cls.SOURCES:
            crawler = crawler_class()
            crawler.set_main_key(key)
            try:
                content = crawler.search(result_attributes)
            except (OSError, HTTPException) as error:
                logger.warning("%s failed: %s", crawler_class.__name__, error)
                failures += 1
                content = []
            prepared_content.append(RankingPreprocessor(bow.count(content),
                                                        crawler_class.tags).get_prepared_ranking())
        if failures == len(cls.SOURCES):
            return None
        if user is not None:
            names = [name for articles in prepared_content for article in articles for name in article["name"]]
            Article(key, [crawler_class().get_original_target() for crawler_class, _ in cls.SOURCES],
                    names, user).save()
        return prepared_content

    def post(self, **context):
        if request.form.get("hidden") == "login":
            return self.get(**context)
        content = self.__search(request.form["key"], get_current_user())
        if content is None:
            return json.dumps([[] for _ in self.SOURCES]), 502
        return json.dumps(content)
