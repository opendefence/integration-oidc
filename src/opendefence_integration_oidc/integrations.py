"""Read every Integration: the OIDC provider's clients come from them"""

from cloudcoil.controller import Controller, Request
from lib_opendefence_core.models.v1alpha1 import Integration


async def reconcile(request: Request[Integration]) -> None:
    """Read the Integration and write nothing: core and its own operator own it."""
    # shortcut: does nothing yet; derive the Integration's OIDC client here when the provider exists


# report_status=False: the operator never writes the status of an Integration
controller = Controller(
    Integration, reconcile, name="integrations", report_status=False, events=False, status_updates=False
)
