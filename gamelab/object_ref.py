import re
from typing import NamedTuple, Optional, Tuple

_ID_RE = re.compile(r"^\s*(?P<kind>[A-Za-z_]+) \(ID=(?P<id>\d+)\)")
_BASE_RE = re.compile(r"^\s*Base at \((?P<x>-?\d+),(?P<y>-?\d+)\)")


class ObjectRef(NamedTuple):
    kind: str
    id: Optional[int]
    position: Optional[Tuple[int, int]]


def parse_ref(text):
    match = _BASE_RE.match(text)
    if match:
        return ObjectRef("Base", None, (int(match["x"]), int(match["y"])))
    match = _ID_RE.match(text)
    if match:
        return ObjectRef(match["kind"], int(match["id"]), None)
    raise ValueError(f"Не удалось прочитать ссылку на объект: {text!r}")
