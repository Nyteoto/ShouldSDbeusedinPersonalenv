from __future__ import annotations

from dataclasses import dataclass, field

from trophic.domain.ids import LayerId, new_id


@dataclass(slots=True)
class Layer:
    """A Photoshop-style stacking layer. Owns a stable identity; node membership
    is tracked on the Node itself (Node.layer_id) so a layer drag is O(1).
    `z` is the paint order — higher draws on top."""

    name: str
    z: int = 0
    visible: bool = True
    locked: bool = False
    id: LayerId = field(default_factory=lambda: LayerId(new_id()))
