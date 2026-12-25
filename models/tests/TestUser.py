from models.User import User
from utils.DBController import DBController


class TestUser(User):
    __test__ = False  # not a test case, despite the name

    def __init__(self):
        super().__init__()
        self.set_email("teste@teste.com")
        self.set_name("Usuário Teste")
        self.set_password("123456")
        self.set_username("usuarioteste")

    def suicide(self):
        return DBController.from_environment().delete("users", {"email": self.get_email(),
                                                                "username": self.get_username()})
