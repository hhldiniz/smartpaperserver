import json

from flask import redirect, request, url_for

from models.Source import Source
from modules.Login import get_current_user, owned_by
from views.BaseView import BaseView


class SourcesView(BaseView):
    def __init__(self, template_name, title="Fontes"):
        super().__init__(template_name, title)

    def get(self, **kwargs):
        user = get_current_user()
        if user is None:
            return redirect(url_for("index"))
        return super().get(sources=Source.get(owned_by(user)), user=user, **kwargs)

    def post(self, **kwargs):
        user = get_current_user()
        if user is None:
            return json.dumps({"result": False})
        urls = [value.strip() for name, value in request.form.items() if name.startswith("source-input")]
        return json.dumps({"result": all([Source(url, user).save() for url in urls if url])})
