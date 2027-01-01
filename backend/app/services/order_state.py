"""Sub-order state machine and derived parent order status (pure rules)."""

from collections.abc import Iterable

from app.enums import OrderStatus, SubOrderStatus
from app.services.errors import ConflictError

ALLOWED_TRANSITIONS: dict[SubOrderStatus, frozenset[SubOrderStatus]] = {
    SubOrderStatus.EN_ATTENTE: frozenset({SubOrderStatus.ACCEPTEE, SubOrderStatus.REFUSEE}),
    SubOrderStatus.ACCEPTEE: frozenset({SubOrderStatus.EN_PREPARATION}),
    SubOrderStatus.EN_PREPARATION: frozenset({SubOrderStatus.PRETE}),
    SubOrderStatus.PRETE: frozenset({SubOrderStatus.LIVREE}),
    SubOrderStatus.LIVREE: frozenset(),
    SubOrderStatus.REFUSEE: frozenset(),
}


def can_transition(current: SubOrderStatus, target: SubOrderStatus) -> bool:
    """Return whether ``current -> target`` is allowed."""
    return target in ALLOWED_TRANSITIONS.get(current, frozenset())


def validate_transition(current: SubOrderStatus, target: SubOrderStatus) -> SubOrderStatus:
    """Return ``target`` or raise a 409 ConflictError for a forbidden transition."""
    if not can_transition(current, target):
        raise ConflictError(f"Transition de statut interdite : {current.value} → {target.value}.")
    return target


def derive_order_status(statuses: Iterable[SubOrderStatus]) -> OrderStatus:
    """Derive the parent order status from its sub-orders (never stored)."""
    values = list(statuses)
    if not values or all(status is SubOrderStatus.EN_ATTENTE for status in values):
        return OrderStatus.EN_ATTENTE
    if all(status is SubOrderStatus.REFUSEE for status in values):
        return OrderStatus.REFUSEE
    if all(status is SubOrderStatus.LIVREE for status in values):
        return OrderStatus.LIVREE
    return OrderStatus.EN_COURS
