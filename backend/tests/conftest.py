"""Test setup: a throwaway storage folder, the offline fake LLM and the hashing embedder.

Environment variables are set before the app is imported, because settings are read at import time.
"""

import os
import shutil
import tempfile

_STORAGE = tempfile.mkdtemp(prefix="ate-tests-")
os.environ.update(
    {
        "STORAGE_DIR": _STORAGE,
        "DATABASE_URL": "",
        "LLM_PROVIDER": "fake",
        "EMBEDDING_MODEL": "hashing",
        "GEMINI_API_KEY": "",
    }
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.llm import get_llm  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c
    shutil.rmtree(_STORAGE, ignore_errors=True)


@pytest.fixture
def fake_llm():
    llm = get_llm()
    llm.replies.clear()
    llm.prompts.clear()
    llm.error = None
    yield llm
    llm.replies.clear()
    llm.error = None


@pytest.fixture
def project(client):
    """A fresh business-report project."""
    p = client.post("/api/projects", json={"name": "Q3 Business Review", "preset": "business_report"}).json()
    yield p
    client.delete(f"/api/projects/{p['id']}")


NOTES = (
    "Quarterly revenue grew 12 percent, driven by subscription sales in Europe.\n\n"
    "Customer churn fell to 3 percent after the onboarding redesign.\n\n"
    "The main risk is rising cloud costs, up 20 percent year over year."
)
SALES_CSV = "Region,Revenue,Growth\nEurope,4.2M,18%\nAsia,2.1M,9%\n"


def upload(client, project_id, files):
    """Upload [(name, bytes)] and return the response. Background processing finishes before it returns."""
    return client.post(f"/api/projects/{project_id}/documents", files=[("files", (n, data)) for n, data in files])


@pytest.fixture
def project_with_docs(client, project):
    r = upload(client, project["id"], [("notes.txt", NOTES.encode()), ("sales.csv", SALES_CSV.encode())])
    assert r.status_code == 202
    return client.get(f"/api/projects/{project['id']}").json()
