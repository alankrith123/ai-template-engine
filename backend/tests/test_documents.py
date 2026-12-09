from conftest import NOTES, upload

from app.config import settings


def test_upload_processes_in_background(client, project_with_docs):
    docs = {d["filename"]: d for d in project_with_docs["documents"]}
    assert docs["notes.txt"]["status"] == "ready" and docs["notes.txt"]["chunk_count"] == 3
    assert docs["sales.csv"]["status"] == "ready" and docs["sales.csv"]["chunk_count"] == 1


def test_search_finds_relevant_passage(client, project_with_docs):
    hits = client.get(f"/api/projects/{project_with_docs['id']}/search", params={"q": "cloud costs risk"}).json()
    assert hits and hits[0]["filename"] == "notes.txt" and hits[0]["location"] == "Paragraph 3"
    assert "cloud costs" in hits[0]["text"]


def test_rejects_bad_uploads(client, project):
    pid = project["id"]
    assert upload(client, pid, [("virus.exe", b"MZ")]).status_code == 415
    assert upload(client, pid, [("old.doc", b"x")]).status_code == 415
    assert upload(client, pid, [("empty.txt", b"")]).status_code == 400


def test_rejects_oversized_upload(client, project, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_mb", 1)
    r = upload(client, project["id"], [("big.txt", b"a" * (1024 * 1024 + 1))])
    assert r.status_code == 413
    assert client.get(f"/api/projects/{project['id']}/documents").json() == []


def test_damaged_pdf_fails_with_reason_and_can_retry(client, project):
    pid = project["id"]
    doc = upload(client, pid, [("broken.pdf", b"%PDF-1.4 not really a pdf")]).json()[0]
    doc = client.get(f"/api/projects/{pid}/documents").json()[0]
    assert doc["status"] == "failed" and "damaged" in doc["error"]
    r = client.post(f"/api/projects/{pid}/documents/{doc['id']}/retry")
    assert r.status_code == 202
    assert client.get(f"/api/projects/{pid}/documents").json()[0]["status"] == "failed"


def test_delete_document_removes_it_from_search(client, project_with_docs):
    pid = project_with_docs["id"]
    notes = next(d for d in project_with_docs["documents"] if d["filename"] == "notes.txt")
    assert client.delete(f"/api/projects/{pid}/documents/{notes['id']}").status_code == 204
    hits = client.get(f"/api/projects/{pid}/search", params={"q": "cloud costs risk"}).json()
    assert all(h["filename"] != "notes.txt" for h in hits)


def test_projects_do_not_share_documents(client, project_with_docs):
    other = client.post("/api/projects", json={"name": "Other", "preset": "blank"}).json()
    assert client.get(f"/api/projects/{other['id']}/search", params={"q": "revenue"}).json() == []
    client.delete(f"/api/projects/{other['id']}")


def test_word_and_markdown_files(client, project):
    import io

    from docx import Document

    buf = io.BytesIO()
    d = Document()
    d.add_paragraph("Board approved the expansion into Brazil.")
    table = d.add_table(rows=2, cols=2)
    table.cell(0, 0).text, table.cell(0, 1).text = "Market", "Budget"
    table.cell(1, 0).text, table.cell(1, 1).text = "Brazil", "1.5M"
    d.save(buf)
    upload(client, project["id"], [("plan.docx", buf.getvalue()), ("notes.md", NOTES.encode())])
    docs = {d["filename"]: d for d in client.get(f"/api/projects/{project['id']}/documents").json()}
    assert docs["plan.docx"]["status"] == "ready" and docs["plan.docx"]["chunk_count"] == 2
    assert docs["notes.md"]["status"] == "ready"
