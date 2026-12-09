def test_presets_listed(client):
    ids = [p["id"] for p in client.get("/api/presets").json()]
    assert ids == ["business_report", "research_summary", "project_proposal", "blank"]


def test_create_project_from_preset(client, project):
    titles = [s["title"] for s in project["sections"]]
    assert titles[0] == "Executive Summary" and len(titles) == 5
    assert [s["position"] for s in project["sections"]] == list(range(5))
    assert all(s["status"] == "empty" for s in project["sections"])


def test_create_project_validation(client):
    assert client.post("/api/projects", json={"name": ""}).status_code == 422
    assert client.post("/api/projects", json={"name": "x", "preset": "nope"}).status_code == 400


def test_list_shows_counts(client, project):
    summary = next(p for p in client.get("/api/projects").json() if p["id"] == project["id"])
    assert summary["section_count"] == 5 and summary["document_count"] == 0 and summary["generated_count"] == 0


def test_update_project(client, project):
    r = client.patch(f"/api/projects/{project['id']}", json={"name": "  Renamed  ", "output_formats": ["docx"]})
    assert r.status_code == 200
    assert r.json()["name"] == "Renamed" and r.json()["output_formats"] == ["docx"]


def test_delete_project(client):
    pid = client.post("/api/projects", json={"name": "Temp", "preset": "blank"}).json()["id"]
    assert client.delete(f"/api/projects/{pid}").status_code == 204
    assert client.get(f"/api/projects/{pid}").status_code == 404


def test_add_section_at_position(client, project):
    pid = project["id"]
    r = client.post(f"/api/projects/{pid}/sections", json={"title": "Risks", "length": "short", "position": 1})
    assert r.status_code == 201 and r.json()["position"] == 1
    titles = [s["title"] for s in client.get(f"/api/projects/{pid}").json()["sections"]]
    assert titles[:3] == ["Executive Summary", "Risks", "Background"]


def test_edit_section_content_marks_it_done(client, project):
    pid, sid = project["id"], project["sections"][0]["id"]
    r = client.patch(f"/api/projects/{pid}/sections/{sid}", json={"content": "Hand-written text."})
    assert r.json()["status"] == "done"
    r = client.patch(f"/api/projects/{pid}/sections/{sid}", json={"content": "  "})
    assert r.json()["status"] == "empty"


def test_section_validation(client, project):
    pid, sid = project["id"], project["sections"][0]["id"]
    assert client.patch(f"/api/projects/{pid}/sections/{sid}", json={"length": "huge"}).status_code == 422
    assert client.patch(f"/api/projects/{pid}/sections/nope", json={"title": "x"}).status_code == 404


def test_reorder_and_delete_sections(client, project):
    pid = project["id"]
    ids = [s["id"] for s in project["sections"]][::-1]
    r = client.put(f"/api/projects/{pid}/sections/order", json={"section_ids": ids})
    assert [s["id"] for s in r.json()] == ids
    assert client.put(f"/api/projects/{pid}/sections/order", json={"section_ids": ids[:2]}).status_code == 400

    assert client.delete(f"/api/projects/{pid}/sections/{ids[0]}").status_code == 204
    positions = [s["position"] for s in client.get(f"/api/projects/{pid}").json()["sections"]]
    assert positions == [0, 1, 2, 3]


def test_sections_belong_to_their_project(client, project):
    other = client.post("/api/projects", json={"name": "Other", "preset": "blank"}).json()
    sid = project["sections"][0]["id"]
    assert client.patch(f"/api/projects/{other['id']}/sections/{sid}", json={"title": "x"}).status_code == 404
    client.delete(f"/api/projects/{other['id']}")
