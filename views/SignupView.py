import json

from flask import request

from models.User import User
from views.BaseView import BaseView


class SignupView(BaseView):
    def __init__(self, template_name, title="Cadastro"):
        super().__init__(template_name, title)

    def post(self, **kwargs):
        name = self.get_post_data("name")
        email = self.get_post_data("email")
        username = self.get_post_data("username")
        password = self.get_post_data("password")
        photo = request.files.get("photo")
        if not username or not password or User.get({"username": username}):
            return json.dumps([{"result": False}])
        user = User(name, email, username, password, photo)
        return json.dumps([{"result": user.save()}])
