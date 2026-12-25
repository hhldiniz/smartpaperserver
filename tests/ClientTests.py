import unittest
from unittest.mock import patch

import mongomock

from models.tests.TestUser import TestUser
from modules.Login import Login


class ClientTestCase(unittest.TestCase):

    def setUp(self):
        for patcher in (patch("utils.DBController.MongoClient", return_value=mongomock.MongoClient()),
                        patch.dict("os.environ", {"MONGODB_URI": f"mongodb://{self.id()}", "DATABASE": "test"})):
            patcher.start()
            self.addCleanup(patcher.stop)


class ClientRegister(ClientTestCase):

    def setUp(self):
        super().setUp()
        self.__test_user = TestUser()

    def test_register(self):
        self.assertEqual(self.__test_user.save(), True)

    def tearDown(self):
        self.__test_user.suicide()


class ClientLogin(ClientTestCase):

    def setUp(self):
        super().setUp()
        self.__test_user = TestUser()
        self.__test_user.save()

    def test_login(self):
        user = Login(self.__test_user).login()
        self.assertEqual(self.__test_user.get_name(), user.get_name())

    def tearDown(self):
        self.__test_user.suicide()


if __name__ == '__main__':
    unittest.main()
