"""
Tiny JSON router used by the mock backend.
"""

from urllib.parse import unquote


class MockApiRouter:
    """Register mock API routes and dispatch requests by method/path."""

    def __init__(self):
        self.routes = []

    def get(self, pattern):
        def decorator(handler):
            self.routes.append(("GET", pattern, handler))
            return handler

        return decorator

    def handle(self, method, path):
        for route_method, pattern, handler in self.routes:
            if route_method != method:
                continue

            params = self._match(pattern, path)
            if params is not None:
                return handler(**params)

        return 404, {"error": f"接口不存在：{method} {path}"}

    def _match(self, pattern, path):
        pattern_parts = self._split_path(pattern)
        path_parts = self._split_path(path)
        if len(pattern_parts) != len(path_parts):
            return None

        params = {}
        for pattern_part, path_part in zip(pattern_parts, path_parts):
            if pattern_part.startswith("{") and pattern_part.endswith("}"):
                params[pattern_part[1:-1]] = path_part
            elif pattern_part != path_part:
                return None

        return params

    def _split_path(self, path):
        return [unquote(part) for part in path.strip("/").split("/") if part]
