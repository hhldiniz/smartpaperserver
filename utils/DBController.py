import os

from pymongo import MongoClient


class DBController:
    # MongoClient is a thread-safe connection pool meant to be shared by the whole process.
    __clients = {}

    def __init__(self, host="localhost", dbname="test", dbuser="", password="", port=27017, uri=None):
        self.__host = host
        self.__dbname = dbname
        self.__dbuser = dbuser
        self.__port = port
        self.__password = password
        self.__uri = uri
        self.__client = None

    @classmethod
    def from_environment(cls):
        """Connect using MONGODB_URI and DATABASE, falling back to the local "test" database."""
        db_controller = cls(uri=os.environ.get("MONGODB_URI"), dbname=os.environ.get("DATABASE") or "test")
        db_controller.connect()
        return db_controller

    def connect(self):
        key = self.__uri or (self.__host, self.__port)
        if key not in self.__clients:
            if self.__uri is None:
                self.__clients[key] = MongoClient(host=self.__host, port=self.__port)
            else:
                self.__clients[key] = MongoClient(self.__uri)
        self.__client = self.__clients[key]

    def select(self, collection, params=None):
        db = self.get_database()
        collection = db[collection]
        return collection.find(params or {}, projection={"_id": False})

    def as_array(self, collection, params=None):
        return list(self.select(collection, params))

    def insert(self, collection, document):
        db = self.get_database()
        collection = db[collection]
        return collection.insert_one(document)

    def update(self, collection, params, changes):
        db = self.get_database()
        collection = db[collection]
        return collection.update_many(params, changes)

    def delete(self, collection, params):
        db = self.get_database()
        collection = db[collection]
        return collection.delete_one(params)

    def get_database(self):
        return self.__client[self.__dbname]

    def get_connection(self):
        return self.__client

    def get_host(self):
        return self.__host

    def get_dbname(self):
        return self.__dbname

    def get_dbuser(self):
        return self.__dbuser

    def set_host(self, new_host):
        self.__host = new_host

    def set_dbname(self, new_dbname):
        self.__dbname = new_dbname
