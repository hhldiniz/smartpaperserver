import io
import json
import unittest
from unittest.mock import patch
from urllib.error import URLError

import mongomock
from mongomock.gridfs import enable_gridfs_integration

from crawlers.Crawler import Crawler
from crawlers.ScieloCrawler import ScieloCrawler
from crawlers.ScienceDirectCrawler import ScienceDirectCrawler
from smartpaperserver import app
from utils.DBController import DBController

enable_gridfs_integration()

SCIELO_HTML = """
<div class="results">
  <div class="item"><div class="line"><a href="https://scielo/1"><strong class="title">Avaliação de
    <em>software</em></strong></a></div></div>
  <div class="item"><div class="line"><a href="https://scielo/2"><strong class="title">Outro &lt;b&gt;</strong></a></div></div>
</div>"""
SCIENCE_DIRECT_HTML = """
<div class="result-item-content"><a class="result-list-title-link" href="/1">A framework</a></div>"""


def fake_request(crawler):
    return SCIELO_HTML if isinstance(crawler, ScieloCrawler) else SCIENCE_DIRECT_HTML


class AppTestCase(unittest.TestCase):
    USER = {"name": "Ana", "email": "ana@example.com", "username": "ana", "password": "segredo"}

    def setUp(self):
        self.mongo = mongomock.MongoClient()
        self.request_mock = None
        for patcher in (patch("utils.DBController.MongoClient", return_value=self.mongo),
                        patch.dict("os.environ", {"MONGODB_URI": f"mongodb://{self.id()}", "DATABASE": "test"})):
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch.object(Crawler, "send_request", autospec=True, side_effect=fake_request)
        self.request_mock = patcher.start()
        self.addCleanup(patcher.stop)
        app.testing = True
        self.client = app.test_client()

    def signup(self, **changes):
        response = self.client.post("/signup", data={**self.USER, **changes})
        return json.loads(response.data)[0]["result"]

    def login(self, **changes):
        response = self.client.post("/authenticate", data={
            "username": self.USER["username"], "password": self.USER["password"], **changes})
        return json.loads(response.data)[0]

    def search(self, key="software"):
        return self.client.post("/", data={"key": key, "hidden": "search"})


class AccountTest(AppTestCase):
    def test_signup_without_photo_uses_default_photo(self):
        self.assertTrue(self.signup())
        self.login()
        with self.client.get("/user_photo") as response:
            self.assertEqual("image/png", response.mimetype)
            self.assertTrue(response.data.startswith(b"\x89PNG"))

    def test_signup_with_photo(self):
        self.assertTrue(self.signup(photo=(io.BytesIO(b"photo bytes"), "ana.png")))
        self.login()
        self.assertEqual(b"photo bytes", self.client.get("/user_photo").data)

    def test_signup_rejects_duplicated_username_and_missing_fields(self):
        self.assertTrue(self.signup())
        self.assertFalse(self.signup(password="outra"))
        self.assertFalse(self.signup(username=""))
        self.assertFalse(self.signup(username="bia", password=""))

    def test_login(self):
        self.signup()
        self.assertEqual({"result": False}, self.login(password="errada"))
        self.assertEqual({"result": True, "user": {"username": "ana", "name": "Ana", "email": "ana@example.com"}},
                         self.login())
        self.assertIn("Ana", self.client.get("/").text)

    def test_password_is_only_stored_hashed(self):
        self.signup()
        self.login()
        self.search()
        stored = self.mongo["test"]["users"].find_one()["password"]
        self.assertNotIn("segredo", stored)
        self.assertEqual({"result": False}, self.login(password=stored))
        self.assertNotIn("password", self.mongo["test"]["articles"].find_one()["user"])
        with self.client.session_transaction() as session:
            self.assertNotIn("password", session["user"])

    def test_plain_text_password_is_migrated_on_login(self):
        legacy_user = {**self.USER, "photo": None}
        self.mongo["test"]["users"].insert_one(dict(legacy_user))
        self.mongo["test"]["sources"].insert_one({"url": "https://antiga", "user": dict(legacy_user)})
        self.assertFalse(self.login(password="errada")["result"])
        self.assertTrue(self.login()["result"])
        self.assertTrue(self.login()["result"])
        self.assertTrue(self.mongo["test"]["users"].find_one()["password"].startswith("scrypt:"))
        self.assertNotIn("password", self.mongo["test"]["sources"].find_one()["user"])
        self.assertIn("https://antiga", self.client.get("/sources").text)

    def test_session_from_older_version_is_logged_out(self):
        with self.client.session_transaction() as session:
            session["user"] = {"username": "ana", "password": "segredo", "name": "Ana"}
        self.assertEqual(302, self.client.get("/history").status_code)

    def test_logout(self):
        self.signup()
        self.login()
        self.assertEqual({"result": True}, json.loads(self.client.get("/logout").data))
        self.assertEqual({"result": False}, json.loads(self.client.get("/logout").data))


class SearchTest(AppTestCase):
    def test_search_returns_one_list_per_source(self):
        science_direct, scielo = json.loads(self.search().data)
        self.assertEqual(["A framework"], science_direct[0]["name"])
        self.assertEqual(["Avaliação de software", "Outro <b>"],
                         [name for article in scielo for name in article["name"]])

    def test_failing_source_does_not_break_the_others(self):
        def only_scielo(crawler):
            if isinstance(crawler, ScienceDirectCrawler):
                raise URLError("blocked")
            return SCIELO_HTML
        self.request_mock.side_effect = only_scielo
        with self.assertLogs("views.IndexView", "WARNING"):
            response = self.search()
        self.assertEqual(200, response.status_code)
        science_direct, scielo = json.loads(response.data)
        self.assertEqual([], science_direct)
        self.assertTrue(scielo)

    def test_search_reports_when_every_source_fails(self):
        self.request_mock.side_effect = URLError("blocked")
        with self.assertLogs("views.IndexView", "WARNING"):
            self.assertEqual(502, self.search().status_code)

    def test_search_key_is_encoded(self):
        crawler = ScieloCrawler()
        crawler.set_main_key("educação & saúde")
        self.assertEqual("https://search.scielo.org/?q=educa%C3%A7%C3%A3o+%26+sa%C3%BAde&where=ORG",
                         crawler.get_target())


class UserPagesTest(AppTestCase):
    def test_search_is_saved_in_the_history(self):
        self.signup()
        self.login()
        self.search("educação")
        self.assertIn("educação", self.client.get("/history").text)
        self.assertEqual(["educação"], json.loads(self.client.get("/articles-names").data))
        response = self.client.get("/download_history")
        self.assertEqual("application/pdf", response.mimetype)
        self.assertTrue(response.data.startswith(b"%PDF"))

    def test_history_belongs_to_the_logged_user(self):
        self.signup()
        self.login()
        self.search("educação")
        self.client.get("/logout")
        self.signup(username="bia", email="bia@example.com")
        self.login(username="bia")
        self.assertNotIn("educação", self.client.get("/history").text)

    def test_sources(self):
        self.signup()
        self.login()
        response = self.client.post("/sources", data={"source-input1": "https://a", "source-input2": "",
                                                      "source-input3": "https://c"})
        self.assertEqual({"result": True}, json.loads(response.data))
        self.assertEqual(["https://a", "https://c"],
                         [source["url"] for source in DBController.from_environment().as_array("sources")])

    def test_anonymous_user(self):
        for path in ("/history", "/sources"):
            self.assertEqual("/", self.client.get(path).location)
        self.assertEqual([], json.loads(self.client.get("/articles-names").data))
        self.assertEqual({"result": False}, json.loads(self.client.post("/sources").data))
        self.assertEqual([{"result": False}], json.loads(self.client.get("/download_history").data))

    def test_public_pages_accept_head_and_get(self):
        for path in ("/", "/about", "/signup"):
            self.assertEqual(200, self.client.get(path).status_code)
            self.assertEqual(200, self.client.head(path).status_code)

    def test_index_login_post_renders_the_page(self):
        self.assertEqual(200, self.client.post("/", data={"hidden": "login"}).status_code)


if __name__ == '__main__':
    unittest.main()
