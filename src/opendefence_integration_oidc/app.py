"""The operator: the Integration controller"""

import logging

from cloudcoil.application import Application
from cloudcoil.controller import HealthServer

from . import integrations

NAME = "oidc-operator"
NAMESPACE = "integration-oidc"
HEALTH_PORT = 8080

app = Application(
    NAME,
    integrations.controller,
    namespace=NAMESPACE,
    leader_election=True,
    health=HealthServer(host="0.0.0.0", port=HEALTH_PORT),  # nosec B104
)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    # httpx logs one line for each request, the lease renewals included
    logging.getLogger("httpx").setLevel(logging.WARNING)
    app.main()
