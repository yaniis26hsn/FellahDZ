from datetime import datetime
from types import SimpleNamespace

import pytest

from app.models import SubOrderStatus
from app.services.errors import ConflictError
from app.services.order_state import apply_transition, can_transition, next_statuses
from app.services.serializers import derive_order_status


def make_sub_order(status: SubOrderStatus):
    return SimpleNamespace(status=status.value, updated_at=datetime(2020, 1, 1))


def test_happy_path_transitions_through_all_states():
    sub = make_sub_order(SubOrderStatus.EN_ATTENTE)
    for target in [
        SubOrderStatus.ACCEPTEE,
        SubOrderStatus.EN_PREPARATION,
        SubOrderStatus.PRETE,
        SubOrderStatus.LIVREE,
    ]:
        assert can_transition(sub.status, target)
        apply_transition(sub, target)
        assert sub.status == target.value
    assert next_statuses(sub.status) == []


def test_refusal_only_allowed_from_pending():
    sub = make_sub_order(SubOrderStatus.EN_ATTENTE)
    assert can_transition(sub.status, SubOrderStatus.REFUSEE)
    assert not can_transition(SubOrderStatus.ACCEPTEE, SubOrderStatus.REFUSEE)
    assert not can_transition(SubOrderStatus.LIVREE, SubOrderStatus.EN_PREPARATION)
    assert can_transition("unknown", SubOrderStatus.ACCEPTEE) is False


def test_invalid_transition_raises_conflict():
    sub = make_sub_order(SubOrderStatus.EN_ATTENTE)
    with pytest.raises(ConflictError):
        apply_transition(sub, SubOrderStatus.LIVREE)
    assert sub.status == SubOrderStatus.EN_ATTENTE.value


def test_next_statuses_are_proposed_correctly():
    assert next_statuses(SubOrderStatus.EN_ATTENTE) == [
        SubOrderStatus.ACCEPTEE,
        SubOrderStatus.REFUSEE,
    ]
    assert next_statuses(SubOrderStatus.ACCEPTEE) == [SubOrderStatus.EN_PREPARATION]
    assert next_statuses(SubOrderStatus.REFUSEE) == []


def test_derived_parent_order_status():
    def statuses(*values):
        return [SimpleNamespace(status=v.value) for v in values]

    assert derive_order_status(statuses(SubOrderStatus.EN_ATTENTE, SubOrderStatus.EN_ATTENTE)) == (
        "en_attente"
    )
    assert derive_order_status(statuses(SubOrderStatus.ACCEPTEE, SubOrderStatus.EN_ATTENTE)) == (
        "en_cours"
    )
    assert derive_order_status(statuses(SubOrderStatus.LIVREE, SubOrderStatus.LIVREE)) == "livree"
    assert derive_order_status(statuses(SubOrderStatus.REFUSEE, SubOrderStatus.REFUSEE)) == (
        "refusee"
    )
    assert derive_order_status(statuses(SubOrderStatus.LIVREE, SubOrderStatus.REFUSEE)) == (
        "en_cours"
    )
