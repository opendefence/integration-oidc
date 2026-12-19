from datetime import UTC, datetime
from typing import cast
from unittest.mock import AsyncMock, Mock

import pytest
from cloudcoil.apimachinery import ObjectMeta
from cloudcoil.controller import Request
from lib_opendefence_core.models.v1alpha1 import (
    API_VERSION,
    ObjectRef,
    User,
    UserBinding,
    UserBindingSpec,
    UserSpec,
)

from opendefence_integration_oidc import users

NOW = datetime(2026, 1, 1, tzinfo=UTC)
BINDING = UserBinding(
    api_version=API_VERSION,
    kind="UserBinding",
    metadata=ObjectMeta(name="user-alpha", namespace="integration-oidc"),
    spec=UserBindingSpec(user_ref=ObjectRef(name="user-alpha")),
)


def user(*, approved: bool = True, revoked: bool = False) -> User:
    return User(
        api_version=API_VERSION,
        kind="User",
        metadata=ObjectMeta(name="user-alpha"),
        spec=UserSpec(
            callsign="Lokki",
            approved_at=NOW if approved else None,
            revoked_at=NOW if revoked else None,
        ),
    )


@pytest.fixture
def calls() -> Mock:
    """Record the UserBinding client calls in order."""
    recorded = Mock()
    recorded.bindings = AsyncMock()
    return recorded


def request_for(calls: Mock, found: User | None, binding: UserBinding | None) -> Request[UserBinding]:
    request = Mock(spec=Request)
    request.name = "user-alpha"
    request.namespace = "integration-oidc"
    request.resource = binding
    request.cached.return_value.get.return_value = found
    request.client = AsyncMock(return_value=calls.bindings)
    calls.attach_mock(request.condition, "condition")
    return cast(Request[UserBinding], request)


def names(calls: Mock) -> list[str]:
    return [call[0] for call in calls.mock_calls]


async def test_wanted_user_without_a_binding_gets_one(calls: Mock) -> None:
    await users.reconcile(request_for(calls, user(), None))
    assert names(calls) == ["bindings.create"]
    created: UserBinding = calls.bindings.create.await_args.args[0]
    assert (created.name, created.namespace, created.spec.user_ref.name) == (
        "user-alpha",
        users.NAMESPACE,
        "user-alpha",
    )


async def test_wanted_user_with_a_binding_is_synced(calls: Mock) -> None:
    await users.reconcile(request_for(calls, user(), BINDING))
    assert names(calls) == ["condition"]
    calls.condition.assert_called_once_with("Synced", True, reason="Bound")


@pytest.mark.parametrize("found", [user(approved=False), user(revoked=True), None])
async def test_unwanted_user_loses_the_binding(calls: Mock, found: User | None) -> None:
    await users.reconcile(request_for(calls, found, BINDING))
    assert names(calls) == ["bindings.delete"]
    calls.bindings.delete.assert_awaited_once_with("user-alpha")


@pytest.mark.parametrize("found", [user(approved=False), None])
async def test_unwanted_user_without_a_binding_is_left_alone(calls: Mock, found: User | None) -> None:
    await users.reconcile(request_for(calls, found, None))
    assert names(calls) == []


def test_user_key() -> None:
    assert users.user_key(user()) == [users.ResourceKey("user-alpha", "integration-oidc")]
