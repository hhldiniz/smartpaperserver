import json
import logging
import os
import secrets
from datetime import datetime
from io import BytesIO

from flask import Flask, session, request, send_file, send_from_directory

from models.Article import Article
from models.User import User
from modules.Login import Login, get_current_user, owned_by
from utils.MakePDF import MakePDF
from views.AboutView import AboutView
from views.HistoryView import HistoryView
from views.IndexView import IndexView
from views.SignupView import SignupView
from views.SourcesView import SourcesView

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")
if not app.secret_key:
    logging.getLogger(__name__).warning(
        "SECRET_KEY is not set: using a random key. Users are logged out on every restart, "
        "and logins do not work with more than one worker process.")
    app.secret_key = secrets.token_hex(32)


@app.route('/articles-names', methods=["GET"])
def get_articles_names():
    user = get_current_user()
    if user is None:
        return json.dumps([])
    return json.dumps([str(article["name"]) for article in Article.get(owned_by(user))])


@app.route('/authenticate', methods=["POST"])
def authenticate():
    user = Login(User(username=request.form["username"], password=request.form["password"])).login()
    if user is None:
        return json.dumps([{"result": False}])
    session["user"] = user.to_public_dict()
    return json.dumps([{"result": True, "user": session["user"]}])


@app.route("/logout")
def logout():
    return json.dumps({"result": session.pop("user", None) is not None})


@app.route("/user_photo", methods=["GET"])
def user_photo():
    user = get_current_user()
    if user is None:
        return json.dumps({"result": False})
    photo = User(username=user["username"], email=user["email"]).read_photo()
    if photo is None:
        return send_from_directory("files", "blank-profile-picture-973460_640.png")
    return send_file(BytesIO(photo), mimetype="image/png")


@app.route("/download_history")
def download_history():
    user = get_current_user()
    if user is None:
        return json.dumps([{"result": False}])
    lines = [f"{datetime.fromtimestamp(article['date']):%d/%m/%Y %H:%M} - {article['name']}"
             for article in Article.get(owned_by(user))]
    pdf = MakePDF("Histórico", lines).generate()
    return send_file(BytesIO(pdf), mimetype="application/pdf", as_attachment=True, download_name="historico.pdf")


index_view = IndexView("index.html")
about_view = AboutView("about.html")
signup_view = SignupView("signup.html")
history_view = HistoryView("history.html")
sources_view = SourcesView("sources.html")

app.add_url_rule("/", methods=["GET", "POST"],
                 view_func=index_view.as_view("index", template_name=index_view.get_template_name()))
app.add_url_rule("/about", view_func=about_view.as_view("about", template_name=about_view.get_template_name()))
app.add_url_rule("/signup", methods=["GET", "POST"],
                 view_func=signup_view.as_view("signup", template_name=signup_view.get_template_name()))
app.add_url_rule("/history", methods=["GET", "POST"],
                 view_func=history_view.as_view("history", template_name=history_view.get_template_name()))
app.add_url_rule("/sources", methods=["GET", "POST"],
                 view_func=sources_view.as_view("sources", template_name=sources_view.get_template_name()))

if __name__ == '__main__':
    app.run()
