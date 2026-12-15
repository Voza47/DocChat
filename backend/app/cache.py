from collections import OrderedDict
from typing import Generic, TypeVar

T = TypeVar("T")


class AnswerCache(Generic[T]):
    """Bounded in-memory LRU cache for repeated identical Q&A queries."""

    def __init__(self, max_size: int = 128) -> None:
        self.max_size = max_size
        self._store: OrderedDict[tuple, T] = OrderedDict()

    @staticmethod
    def make_key(question: str, doc_ids: list[str] | None, k: int) -> tuple:
        normalized_q = " ".join(question.strip().lower().split())
        normalized_docs = tuple(sorted(doc_ids)) if doc_ids else ()
        return (normalized_q, normalized_docs, k)

    def get(self, key: tuple) -> T | None:
        if key not in self._store:
            return None
        self._store.move_to_end(key)
        return self._store[key]

    def set(self, key: tuple, value: T) -> None:
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = value
        if len(self._store) > self.max_size:
            self._store.popitem(last=False)

    def clear(self) -> None:
        self._store.clear()

    def __len__(self) -> int:
        return len(self._store)
