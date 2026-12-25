from werkzeug.security import generate_password_hash

from utils.DBController import DBController
from utils.HandlePhotoUpload import HandlePhotoUpload


class User:
    def __init__(self, name="", email="", username="", password="", photo=None):
        self.__name = name
        self.__email = email
        self.__username = username
        self.__password = password
        self.__photo = photo
        self.__id = None

    def get_id(self):
        return self.__id

    def set_name(self, name):
        self.__name = name

    def set_email(self, email):
        self.__email = email

    def set_username(self, username):
        self.__username = username

    def set_password(self, password):
        self.__password = password

    def set_photo(self, photo):
        self.__photo = photo

    def get_name(self):
        return self.__name

    def get_email(self):
        return self.__email

    def get_username(self):
        return self.__username

    def get_password(self):
        return self.__password

    def get_photo(self):
        return self.__photo

    def to_public_dict(self):
        """Data that is safe to keep in the session and in other documents (no password)."""
        return {"username": self.__username, "name": self.__name, "email": self.__email}

    def read_photo(self):
        """Return the bytes of the saved photo, or None if the user has no photo."""
        documents = self.get({"username": self.__username, "email": self.__email})
        file_id = documents[0].get("photo") if documents else None
        if file_id is None:
            return None
        return HandlePhotoUpload(DBController.from_environment().get_database()).read(file_id)

    def __save_photo(self, db_controller):
        if not self.__photo:
            return None
        return HandlePhotoUpload(db_controller.get_database()).put(self.__photo)

    def save(self):
        db_controller = DBController.from_environment()
        insert_result = db_controller.insert("users",
                                             {
                                                 "name": self.__name,
                                                 "username": self.__username,
                                                 "password": generate_password_hash(self.__password),
                                                 "email": self.__email,
                                                 "photo": self.__save_photo(db_controller)
                                             })
        return insert_result.inserted_id is not None

    @staticmethod
    def get(select_filter):
        return DBController.from_environment().as_array("users", select_filter)
