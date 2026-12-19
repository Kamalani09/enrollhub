"""Local teaching mode. Enable with --settings=config.sql_demo."""
import re

from django.db import connection

from .settings import *  # noqa: F403


def show_sql(execute, sql, params, many, context):
    # Print the SQL template only. Never interpolate user-provided values.
    if re.search(r'\b(?:FROM|INTO|UPDATE|JOIN) "(?:courses|enrollments)"', sql):
        print(f"\n[SQL] {sql}\n", flush=True)
    return execute(sql, params, many, context)


def trace_enrollment(get_response):
    def middleware(request):
        if request.path in ("/", "/enrollments/") or request.path.startswith("/courses/"):
            print(f"\n>>> {request.method} {request.path}", flush=True)
            with connection.execute_wrapper(show_sql):
                return get_response(request)
        return get_response(request)

    return middleware


if DEBUG:
    MIDDLEWARE = [*MIDDLEWARE, "config.sql_demo.trace_enrollment"]
