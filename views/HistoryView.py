from flask import redirect, url_for

from models.Article import Article
from modules.Login import get_current_user, owned_by
from views.BaseView import BaseView


class HistoryView(BaseView):
    def __init__(self, template_name, title="Histórico"):
        super().__init__(template_name, title)

    def get(self, **kwargs):
        user = get_current_user()
        if user is None:
            return redirect(url_for("index"))
        return super().get(articles=Article.get(owned_by(user)), user=user, **kwargs)
