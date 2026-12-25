import hmac

from flask import session
from werkzeug.security import check_password_hash, generate_password_hash

from models.User import User
from utils.DBController import DBController

HASH_PREFIXES = ("scrypt:", "pbkdf2:")


class Login:
    def __init__(self, user):
        self.__user = user

    def login(self):
        """Return the User that matches the username and password, or None."""
        username = self.__user.get_username()
        password = self.__user.get_password()
        for document in User.get({"username": username}):
            if self.__password_matches(document, password):
                return User(name=document["name"], email=document["email"], username=username)
        return None

    @classmethod
    def __password_matches(cls, document, password):
        stored = document["password"]
        if stored.startswith(HASH_PREFIXES):
            return check_password_hash(stored, password)
        if hmac.compare_digest(stored.encode(), password.encode()):
            cls.__remove_plain_text_password(document)
            return True
        return False

    @staticmethod
    def __remove_plain_text_password(document):
        """Migrate an account created before passwords were hashed."""
        db_controller = DBController.from_environment()
        db_controller.update("users", {"username": document["username"], "password": document["password"]},
                             {"$set": {"password": generate_password_hash(document["password"])}})
        # Articles and sources used to embed the whole user document, including the password.
        owner = owned_by(document)
        for collection in ("articles", "sources"):
            db_controller.update(collection, owner, {"$unset": {"user.password": ""}})


def get_current_user():
    """Return the public data of the logged-in user, or None."""
    user = session.get("user")
    # Sessions from older versions have the password instead of the email; those users must log in again.
    return user if user and "email" in user else None


def owned_by(user):
    """Filter for the documents that belong to the given user."""
    return {"user.username": user["username"], "user.email": user["email"]}
