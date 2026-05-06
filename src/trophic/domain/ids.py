from __future__ import annotations

import uuid
from typing import NewType

NodeId = NewType("NodeId", str)
DefinitionId = NewType("DefinitionId", str)
RelationshipId = NewType("RelationshipId", str)
LayerId = NewType("LayerId", str)


def new_id() -> str:
    return uuid.uuid4().hex
