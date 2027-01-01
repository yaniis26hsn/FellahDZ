"""Unit tests for the sub-order state machine and derived parent status."""

import pytest

from app.enums import OrderStatus, SubOrderStatus
from app.services.errors import ConflictError
from app.services.order_state import (
    can_transition,
    derive_order_status,
    validate_transition,
)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (SubOrderStatus.EN_ATTENTE, SubOrderStatus.ACCEPTEE),
        (SubOrderStatus.EN_ATTENTE, SubOrderStatus.REFUSEE),
        (SubOrderStatus.ACCEPTEE, SubOrderStatus.EN_PREPARATION),
        (SubOrderStatus.EN_PREPARATION, SubOrderStatus.PRETE),
        (SubOrderStatus.PRETE, SubOrderStatus.LIVREE),
    ],
)
def test_allowed_transitions(current, target):
    assert can_transition(current, target) is True
    assert validate_transition(current, target) is target


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (SubOrderStatus.EN_ATTENTE, SubOrderStatus.PRETE),
        (SubOrderStatus.EN_ATTENTE, SubOrderStatus.LIVREE),
        (SubOrderStatus.ACCEPTEE, SubOrderStatus.LIVREE),
        (SubOrderStatus.EN_PREPARATION, SubOrderStatus.ACCEPTEE),
        (SubOrderStatus.PRETE, SubOrderStatus.REFUSEE),
        (SubOrderStatus.LIVREE, SubOrderStatus.ACCEPTEE),
        (SubOrderStatus.REFUSEE, SubOrderStatus.ACCEPTEE),
    ],
)
def test_forbidden_transitions_raise_409(current, target):
    assert can_transition(current, target) is False
    with pytest.raises(ConflictError) as exc_info:
        validate_transition(current, target)

    assert exc_info.value.status_code == 409


def test_parent_status_is_derived_from_sub_orders():
    assert (
        derive_order_status([SubOrderStatus.EN_ATTENTE, SubOrderStatus.EN_ATTENTE])
        is OrderStatus.EN_ATTENTE
    )
    assert (
        derive_order_status([SubOrderStatus.REFUSEE, SubOrderStatus.REFUSEE]) is OrderStatus.REFUSEE
    )
    assert derive_order_status([SubOrderStatus.LIVREE, SubOrderStatus.LIVREE]) is OrderStatus.LIVREE
    assert (
        derive_order_status([SubOrderStatus.LIVREE, SubOrderStatus.EN_ATTENTE])
        is OrderStatus.EN_COURS
    )
    assert (
        derive_order_status([SubOrderStatus.ACCEPTEE, SubOrderStatus.REFUSEE])
        is OrderStatus.EN_COURS
    )
