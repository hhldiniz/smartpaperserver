from abc import ABC, abstractmethod


class CountMethod(ABC):
    @abstractmethod
    def count(self, result_set, get_text=str):
        pass
