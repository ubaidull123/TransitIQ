"""Run after migration and frontend build against a disposable local database."""
import os
import subprocess
import time
from contextlib import contextmanager
from uuid import uuid4

import httpx


@contextmanager
def server():
    env = dict(os.environ, API_HOST="127.0.0.1", TRANSITIQ_MODEL="demo")
    url = "http://127.0.0.1:" + env.get("API_PORT", "8765")
    proc = subprocess.Popen(["transitiq-api"], env=env)
    try:
        with httpx.Client(base_url=url, trust_env=False, timeout=15) as client:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError("API exited during startup")
                try:
                    client.get("/health").raise_for_status()
                    break
                except httpx.ConnectError:
                    time.sleep(0.2)
            else:
                raise TimeoutError("API did not start")
            yield client
    finally:
        proc.terminate()
        proc.wait(timeout=15)


def main():
    shipment = "DEMO-" + uuid4().hex
    path = f"/exceptions/{shipment}"
    ticket = dict(
        shipment_id=shipment, source="manual", reported_at="2026-01-12T08:00:00Z",
        origin="Busan", destination="Hamburg", carrier="Example Lines",
        raw_text="Customs hold pending invoice review",
    )
    with server() as client:
        assert 'id="root"' in client.get("/").raise_for_status().text
        assert client.post("/exceptions", json=ticket).status_code == 201
        assert client.post("/exceptions", json=ticket).status_code == 409
        first = client.get(path + "/analysis").raise_for_status().json()
        assert first["exception_type"] == "customs_hold"
        assert len(first["actions"]) == 1
        rerun = client.post(path + "/analyze").raise_for_status().json()
        assert rerun["analysis_error"] is None
        assert rerun["actions"] == first["actions"]
        assert len(rerun["analysis_history"]) == 2

    with server() as client:
        assert client.get(path + "/analysis").raise_for_status().json() == rerun


if __name__ == "__main__":
    main()
