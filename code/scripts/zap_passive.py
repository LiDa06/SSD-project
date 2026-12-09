from http.client import HTTPConnection
from json import dumps, loads
from os import environ
from re import sub
from time import monotonic, sleep
from urllib.parse import urlencode, urlsplit

from record_http import record

HOST = "127.0.0.1"
PORT = 18090
BASE = "http://api:8000"
CONTEXT = "duck-orders-local"


def zap(path: str, **params):
    connection = HTTPConnection(HOST, PORT, timeout=5)
    try:
        query = urlencode(params)
        connection.request("GET", f"/JSON/{path}/?{query}", headers={
            "X-ZAP-API-Key": environ["ZAP_API_KEY"],
        })
        response = connection.getresponse()
        data = loads(response.read())
        if response.status != 200 or "code" in data:
            raise RuntimeError(f"ZAP did not complete {path}")
        return data
    finally:
        connection.close()


def wait_until_ready():
    deadline = monotonic() + 60
    while monotonic() < deadline:
        try:
            return zap("core/view/version")["version"]
        except (OSError, RuntimeError, ValueError):
            sleep(1)
    raise RuntimeError("The local ZAP proxy did not become ready")


def main():
    version = wait_until_ready()
    zap("core/action/setMode", mode="safe")
    zap("context/action/newContext", contextName=CONTEXT)
    scope = f"{BASE}/.*"
    zap("context/action/includeInContext", contextName=CONTEXT, regex=scope)
    zap("context/action/setContextInScope", contextName=CONTEXT, booleanInScope="true")
    zap("pscan/action/setScanOnlyInScope", onlyInScope="true")

    evidence = record(through_zap=True)
    deadline = monotonic() + 60
    while int(zap("pscan/view/recordsToScan")["recordsToScan"]) != 0:
        if monotonic() >= deadline:
            raise RuntimeError("The passive scanner queue did not drain")
        sleep(1)

    alerts = zap("alert/view/alerts", baseurl=BASE)["alerts"]
    report = {
        "zap_version": version,
        "mode": zap("core/view/mode")["mode"],
        "scope": scope,
        "only_in_scope": zap("pscan/view/scanOnlyInScope")["scanOnlyInScope"],
        "rules": zap("pscan/view/scanners")["scanners"],
        "records_left": 0,
        "http": evidence,
        "alerts": [
            {
                "rule": alert["pluginId"],
                "name": alert["alert"],
                "risk": alert["risk"],
                "confidence": alert["confidence"],
                "method": alert.get("method"),
                "route": sub(r"/\d+(?=/|$)", "/{id}", urlsplit(alert["url"]).path),
            }
            for alert in alerts
        ],
    }
    print(dumps(report, indent=2))


if __name__ == "__main__":
    main()
