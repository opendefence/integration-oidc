"""One UserBinding for each approved User"""

from cloudcoil.apimachinery import ObjectMeta
from cloudcoil.controller import Controller, Request, ResourceKey
from lib_opendefence_core.models.v1alpha1 import (
    API_VERSION,
    SYNCED_CONDITION,
    ObjectRef,
    User,
    UserBinding,
    UserBindingSpec,
)

NAMESPACE = "integration-oidc"


def wanted(user: User) -> bool:
    """Return True for an approved, not revoked User."""
    return user.spec.approved_at is not None and user.spec.revoked_at is None


async def reconcile(request: Request[UserBinding]) -> None:
    """Keep the binding exactly while the User is wanted."""
    user = request.cached(User).get(request.name)
    bindings_client = await request.client(UserBinding)
    if user is None or not wanted(user):
        if request.resource is not None:
            await bindings_client.delete(request.name)
        return
    if request.resource is None:
        await bindings_client.create(
            UserBinding(
                api_version=API_VERSION,
                kind="UserBinding",
                metadata=ObjectMeta(name=request.name, namespace=request.namespace),
                spec=UserBindingSpec(user_ref=ObjectRef(name=request.name)),
            )
        )
        return
    # Nothing to provision yet; core counts a binding without Synced as pending
    request.condition(SYNCED_CONDITION, True, reason="Bound")


bindings = Controller(UserBinding, reconcile, name="userbindings", events=False, status_updates=False)


def user_key(user: User) -> list[ResourceKey]:
    return [ResourceKey(user.name, NAMESPACE)] if user.name else []


bindings.watch(User, mapper=user_key)
