"""
Local mock backend entry point.

Run from the python directory with:
    python ../mock/main.py
"""

from api.orders import register as register_order_routes
from utils.router import MockApiRouter
from utils.server import run_server


API_ROUTE_REGISTRARS = [register_order_routes]


def build_router():
    router = MockApiRouter()
    for register_routes in API_ROUTE_REGISTRARS:
        register_routes(router)
    return router


def main():
    run_server(build_router())


if __name__ == "__main__":
    main()
