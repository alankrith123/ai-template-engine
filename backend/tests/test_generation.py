import json


def stream(client, url, body=None):
    """POST to a Server-Sent Events endpoint; return (status, events or error body)."""
    with client.stream("POST", url, json=body or {}) as r:
        if r.status_code != 200:
            return r.status_code, json.loads(r.read())
        return 200, [json.loads(line[6:]) for line in r.iter_lines() if line.startswith("data: ")]


def section_url(project, index=0):
    return f"/api/projects/{project['id']}/sections/{project['sections'][index]['id']}/generate"


def test_llm_status(client):
    assert client.get("/api/llm/status").json() == {"provider": "fake", "model": "fake", "ready": True, "detail": "Offline demo model"}


def test_generate_needs_documents(client, project, fake_llm):
    code, body = stream(client, section_url(project))
    assert code == 400 and "Upload" in body["detail"]


def test_generate_streams_and_saves(client, project_with_docs, fake_llm):
    fake_llm.replies.append("Revenue grew 12 percent [1]. Europe grew fastest [2], and churn fell [1].")
    code, events = stream(client, section_url(project_with_docs))
    assert code == 200
    assert events[0]["type"] == "sources" and len(events[0]["sources"]) >= 2
    assert any(e["type"] == "delta" for e in events)
    done = events[-1]
    assert done["type"] == "done"
    section = done["section"]
    assert section["status"] == "done" and section["generated_at"]
    assert section["content"] == "Revenue grew 12 percent [^1]. Europe grew fastest [^2], and churn fell [^1]."
    assert [c["number"] for c in section["citations"]] == [1, 2]
    assert all(c["filename"] and c["snippet"] for c in section["citations"])

    saved = client.get(f"/api/projects/{project_with_docs['id']}").json()["sections"][0]
    assert saved["content"] == section["content"]


def test_prompt_contains_sources_and_requirements(client, project_with_docs, fake_llm):
    stream(client, section_url(project_with_docs))
    prompt = fake_llm.prompts[-1]
    assert "SECTION TO WRITE: Executive Summary" in prompt
    assert "[1] " in prompt and "Length: about 250 words" in prompt
    assert "OTHER SECTIONS" in prompt and "Background" in prompt


def test_invalid_citation_numbers_are_dropped(client, project_with_docs, fake_llm):
    fake_llm.replies.append("## Executive Summary\nGrowth was strong [1, 2] [^2] and costs rose [99].")
    _, events = stream(client, section_url(project_with_docs))
    content = events[-1]["section"]["content"]
    assert not content.startswith("#")  # repeated title heading removed
    assert "[99]" not in content and "[^1][^2]" in content


def test_llm_failure_is_reported(client, project_with_docs, fake_llm):
    fake_llm.error = "Can't reach Ollama"
    code, events = stream(client, section_url(project_with_docs, 1))
    assert code == 200 and events[-1] == {"type": "error", "message": "Can't reach Ollama"}
    section = client.get(f"/api/projects/{project_with_docs['id']}").json()["sections"][1]
    assert section["status"] == "error" and section["error"] == "Can't reach Ollama"


def test_failed_regeneration_keeps_previous_content(client, project_with_docs, fake_llm):
    fake_llm.replies.append("First version [1].")
    stream(client, section_url(project_with_docs, 2))
    fake_llm.error = "timeout"
    stream(client, section_url(project_with_docs, 2))
    section = client.get(f"/api/projects/{project_with_docs['id']}").json()["sections"][2]
    assert section["content"] == "First version [^1]." and section["status"] == "done" and section["error"] == "timeout"


def test_outline_assist_adds_section_and_keeps_content(client, project_with_docs, fake_llm):
    pid = project_with_docs["id"]
    stream(client, section_url(project_with_docs))  # write the first section
    sections = client.get(f"/api/projects/{pid}").json()["sections"]
    proposal = [{"id": s["id"], "title": s["title"], "tone": s["tone"], "length": s["length"], "focus": s["focus"]} for s in sections]
    proposal.insert(3, {"id": None, "title": "Risks", "tone": "analytical", "length": "SHORT", "focus": "cost and churn risks"})
    fake_llm.replies.append("```json\n" + json.dumps({"message": "Added a Risks section.", "sections": proposal}) + "\n```")

    r = client.post(f"/api/projects/{pid}/outline/assist", json={"instruction": "Add a Risks section after Analysis"})
    assert r.status_code == 200 and r.json()["message"] == "Added a Risks section."
    new = r.json()["project"]["sections"]
    assert [s["title"] for s in new][3] == "Risks" and new[3]["length"] == "short"
    assert new[0]["id"] == sections[0]["id"] and new[0]["content"]  # kept section keeps its text


def test_outline_assist_rejects_bad_replies(client, project, fake_llm):
    pid = project["id"]
    fake_llm.replies.append("Sure! Here is your outline.")
    assert client.post(f"/api/projects/{pid}/outline/assist", json={"instruction": "shorter"}).status_code == 502
    fake_llm.replies.append(json.dumps({"message": "Done", "sections": []}))
    assert client.post(f"/api/projects/{pid}/outline/assist", json={"instruction": "shorter"}).status_code == 502
    assert len(client.get(f"/api/projects/{pid}").json()["sections"]) == 5  # unchanged


def test_stream_is_not_buffered_by_proxies(client, project_with_docs, fake_llm):
    # Without no-transform, the Next.js proxy gzips the stream and delivers it all at once at the end.
    with client.stream("POST", section_url(project_with_docs), json={}) as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        assert "no-transform" in r.headers["cache-control"]
        assert r.headers["x-accel-buffering"] == "no"
        r.read()
