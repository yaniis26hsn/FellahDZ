"""Machine à états du cycle de vie d'une Sous-Commande."""

from app.models import SubOrder, SubOrderStatus, utcnow
from app.services.errors import ConflictError

TRANSITIONS: dict[SubOrderStatus, set[SubOrderStatus]] = {
    SubOrderStatus.EN_ATTENTE: {SubOrderStatus.ACCEPTEE, SubOrderStatus.REFUSEE},
    SubOrderStatus.ACCEPTEE: {SubOrderStatus.EN_PREPARATION},
    SubOrderStatus.EN_PREPARATION: {SubOrderStatus.PRETE},
    SubOrderStatus.PRETE: {SubOrderStatus.LIVREE},
    SubOrderStatus.LIVREE: set(),
    SubOrderStatus.REFUSEE: set(),
}


def next_statuses(current: SubOrderStatus | str) -> list[SubOrderStatus]:
    return sorted(TRANSITIONS[SubOrderStatus(current)], key=lambda s: list(SubOrderStatus).index(s))


def can_transition(current: SubOrderStatus | str, target: SubOrderStatus | str) -> bool:
    try:
        current_status = SubOrderStatus(current)
        target_status = SubOrderStatus(target)
    except ValueError:
        return False
    return target_status in TRANSITIONS[current_status]


def apply_transition(sub_order: SubOrder, target: SubOrderStatus | str) -> SubOrder:
    target_status = SubOrderStatus(target)
    if not can_transition(sub_order.status, target_status):
        raise ConflictError(f"Transition interdite : {sub_order.status} -> {target_status.value}")
    sub_order.status = target_status.value
    sub_order.updated_at = utcnow()
    return sub_order
