import io
import json
import os
import unittest
from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

import mongomock
from mongomock.gridfs import enable_gridfs_integration

from smartpaperserver import app
from utils.DBController import DBController

enable_gridfs_integration()


def create_work(title, **changes):
    return {"id": "https://openalex.org/W1", "display_name": title, "doi": "https://doi.org/10.1/a",
            "primary_location": {"landing_page_url": "https://revista/a"}, "publication_year": 2020,
            "authorships": [{"author": {"display_name": "Ana"}}, {"author": {"display_name": "Bia"}}], **changes}


OPENALEX_RESPONSE = {"results": [create_work("Avaliação de <i>modelos</i>  &amp; dados"),
                                 create_work(None),
                                 create_work("Se p < 0.05 e q > 3"),
                                 create_work("A framework")]}


class AppTestCase(unittest.TestCase):
    USER = {"name": "Ana", "email": "ana@example.com", "username": "ana", "password": "segredo"}

    def setUp(self):
        self.mongo = mongomock.MongoClient()
        for patcher in (patch("utils.DBController.MongoClient", return_value=self.mongo),
                        patch.dict("os.environ", {"MONGODB_URI": f"mongodb://{self.id()}", "DATABASE": "test"})):
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch("clients.OpenAlexClient.urlopen",
                        side_effect=lambda *args, **kwargs: io.BytesIO(json.dumps(OPENALEX_RESPONSE).encode()))
        self.urlopen = patcher.start()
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
    def test_search_returns_clean_ranked_titles(self):
        articles, = json.loads(self.search().data)
        self.assertEqual([["A framework"], ["Avaliação de modelos & dados"], ["Se p < 0.05 e q > 3"]],
                         [article["name"] for article in articles])

    def test_article_details(self):
        article = json.loads(self.search().data)[0][0]
        self.assertEqual({"name": ["A framework"], "content": "", "link": "https://doi.org/10.1/a",
                          "authors": ["Ana", "Bia"], "year": 2020}, article)

    def test_missing_details_and_link_fallbacks(self):
        works = [create_work("Sem DOI", doi=None),
                 create_work("Sem página", doi=None, primary_location=None),
                 create_work("Link inseguro", doi=None, primary_location={"landing_page_url": "javascript:alert(1)"}),
                 create_work("Incompleto", authorships=[{"author": {"display_name": None}}], publication_year=None)]
        self.urlopen.side_effect = lambda *args, **kwargs: io.BytesIO(json.dumps({"results": works}).encode())
        articles, = json.loads(self.search().data)
        self.assertEqual(["https://revista/a", "https://openalex.org/W1", "https://openalex.org/W1",
                          "https://doi.org/10.1/a"], [article["link"] for article in articles])
        self.assertEqual(([], None), (articles[3]["authors"], articles[3]["year"]))

    def test_request(self):
        with patch.dict("os.environ", {"OPENALEX_API_KEY": "chave"}):
            self.search("educação & saúde")
        request = self.urlopen.call_args.args[0]
        self.assertEqual(["educação & saúde"], parse_qs(urlsplit(request.full_url).query)["search"])
        self.assertEqual("Bearer chave", request.get_header("Authorization"))
        self.assertNotIn("chave", request.full_url)

    def test_api_key_is_optional(self):
        with patch.dict("os.environ"):
            os.environ.pop("OPENALEX_API_KEY", None)
            self.search()
        self.assertFalse(self.urlopen.call_args.args[0].has_header("Authorization"))

    def test_blank_key_does_not_make_a_request(self):
        self.assertEqual([[]], json.loads(self.search("  ").data))
        self.urlopen.assert_not_called()

    def test_failed_search(self):
        for failure in (URLError("offline"), lambda *args, **kwargs: io.BytesIO(b"<html>")):
            self.urlopen.side_effect = failure
            with self.assertLogs("views.IndexView", "WARNING"):
                self.assertEqual(502, self.search().status_code)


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
