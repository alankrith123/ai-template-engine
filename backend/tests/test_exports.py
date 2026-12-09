import io

from docx import Document
from pptx import Presentation
from test_generation import section_url, stream


def test_export_needs_content(client, project):
    r = client.post(f"/api/projects/{project['id']}/exports", json={"format": "docx"})
    assert r.status_code == 400


def _write_two_sections(client, project, fake_llm):
    fake_llm.replies += ["Revenue grew 12 percent [1]. Europe led [2].", "- Cloud costs rose [1]\n- Churn fell [2]"]
    stream(client, section_url(project, 0))
    stream(client, section_url(project, 2))


def test_docx_export(client, project_with_docs, fake_llm):
    pid = project_with_docs["id"]
    _write_two_sections(client, project_with_docs, fake_llm)
    r = client.post(f"/api/projects/{pid}/exports", json={"format": "docx"})
    assert r.status_code == 201 and r.json()["filename"].endswith(".docx")

    download = client.get(f"/api/projects/{pid}/exports/{r.json()['id']}/download")
    assert download.status_code == 200 and "attachment" in download.headers["content-disposition"]
    doc = Document(io.BytesIO(download.content))
    texts = [p.text for p in doc.paragraphs]
    assert texts[0] == "Q3 Business Review"
    assert "Executive Summary" in texts and "References" in texts and "Not written yet." in texts
    assert any(p.style.name == "List Bullet" for p in doc.paragraphs)
    superscripts = [run.text for p in doc.paragraphs for run in p.runs if run.font.superscript]
    assert superscripts and all(s.isdigit() for s in superscripts)


def test_pptx_export(client, project_with_docs, fake_llm):
    pid = project_with_docs["id"]
    _write_two_sections(client, project_with_docs, fake_llm)
    r = client.post(f"/api/projects/{pid}/exports", json={"format": "pptx"})
    assert r.status_code == 201
    prs = Presentation(io.BytesIO(client.get(f"/api/projects/{pid}/exports/{r.json()['id']}/download").content))
    # title + agenda + 5 sections + references
    assert len(prs.slides) == 8
    assert round(prs.slide_width / 914400, 2) == 13.33
    exec_summary = prs.slides[2]
    assert exec_summary.notes_slide.notes_text_frame.text.startswith("Revenue grew 12 percent")


def test_list_and_delete_exports(client, project_with_docs, fake_llm):
    pid = project_with_docs["id"]
    _write_two_sections(client, project_with_docs, fake_llm)
    export_id = client.post(f"/api/projects/{pid}/exports", json={"format": "docx"}).json()["id"]
    assert [e["id"] for e in client.get(f"/api/projects/{pid}/exports").json()] == [export_id]
    assert client.delete(f"/api/projects/{pid}/exports/{export_id}").status_code == 204
    assert client.get(f"/api/projects/{pid}/exports/{export_id}/download").status_code == 404
