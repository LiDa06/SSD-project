from json import dumps
from os import geteuid
from pathlib import Path

from sqlalchemy import text

from app.db import get_engine


def inspect_runtime() -> dict:
    status = dict(
        line.split(":", 1)
        for line in Path("/proc/self/status").read_text().splitlines()
        if ":" in line
    )
    query = text(
        """
        SELECT current_user AS api_role,
               rolsuper,
               rolcreatedb,
               rolcreaterole,
               rolreplication,
               current_setting('server_version') AS postgres_version
        FROM pg_roles
        WHERE rolname = current_user
        """
    )
    with get_engine().connect() as connection:
        database = dict(connection.execute(query).mappings().one())
    result = {
        "api_uid": geteuid(),
        "effective_capabilities": status["CapEff"].strip(),
        "no_new_privileges": status["NoNewPrivs"].strip() == "1",
        "database": database,
    }
    if result["api_uid"] == 0 or int(result["effective_capabilities"], 16) != 0:
        raise RuntimeError("The API process has elevated privileges")
    if not result["no_new_privileges"]:
        raise RuntimeError("The API may gain privileges")
    if any(database[key] for key in ("rolsuper", "rolcreatedb", "rolcreaterole", "rolreplication")):
        raise RuntimeError("The API database role has administrative rights")
    return result


if __name__ == "__main__":
    print(dumps(inspect_runtime(), indent=2))
