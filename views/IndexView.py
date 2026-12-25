import json
import logging
from http.client import HTTPException

from flask import request

from clients.OpenAlexClient import OpenAlexClient
from models.Article import Article
from modules.Login import get_current_user
from utils.BagOfWords import Bow, BowTypes
from views.BaseView import BaseView

logger = logging.getLogger(__name__)


class IndexView(BaseView):
    def __init__(self, template_name):
        super().__init__(template_name, "Index")

    def get(self, **context):
        return super().get(user=get_current_user(), **context)

    @staticmethod
    def __search(key, user):
        """Return the ranked articles, or None if the search could not be made."""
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
        try:
            articles = OpenAlexClient().search(key) if key.strip() else []
        except (OSError, HTTPException, ValueError) as error:
            logger.warning("OpenAlex search failed: %s", error)
            return None
        ranked_articles = [article for article, _ in bow.count(articles, get_text=lambda article: article["title"])]
        if user is not None:
            Article(key, OpenAlexClient.URL, [article["title"] for article in ranked_articles], user).save()
        # The client expects one list of articles per source, each article with a list of names.
        return [[{"name": [article["title"]], "content": "", "link": article["link"],
                  "authors": article["authors"], "year": article["year"]} for article in ranked_articles]]

    def post(self, **context):
        if request.form.get("hidden") == "login":
            return self.get(**context)
        content = self.__search(request.form["key"], get_current_user())
        if content is None:
            return json.dumps([[]]), 502
        return json.dumps(content)
