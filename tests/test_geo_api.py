"""API tests for Part 3: grounding, ownership and authentication."""

from conftest import UserRole, auth, make_pdf, make_user, token_for


def _setup(client):
    make_user("owner@example.com", UserRole.GEOLOGIST)
    make_user("other@example.com", UserRole.GEOLOGIST)
    make_user("admin@example.com", UserRole.ADMINISTRATOR)
    owner = auth(token_for(client, "owner@example.com"))
    ids = []
    for depth in (125, 140):
        pdf = make_pdf(["Borehole ID: BH-KR-001", f"Depth: {depth} metres"])
        response = client.post("/analyze-document", headers=owner,
                               files={"file": (f"{depth}.pdf", pdf, "application/pdf")})
        assert response.status_code == 200, response.text
        ids.append(response.json()["analysis_id"])
    return owner, ids


def test_endpoints_require_login(client):
    assert client.get("/geo/documents").status_code == 401
    for path in ("ask", "discrepancies", "compare"):
        assert client.post(f"/geo/{path}", json={"question": "depth?"}).status_code == 401


def test_ask_discrepancies_and_compare(client):
    owner, ids = _setup(client)
    answer = client.post("/geo/ask", headers=owner,
                         json={"question": "What is the depth?", "analysis_ids": ids}).json()
    assert answer["grounded"] and answer["evidence"][0]["page_number"] == 1
    found = client.post("/geo/discrepancies", headers=owner, json={"analysis_ids": ids}).json()
    assert [d["field"] for d in found["discrepancies"]] == ["depth"]
    compared = client.post("/geo/compare", headers=owner, json={"analysis_ids": ids})
    assert compared.status_code == 200
    assert client.post("/geo/compare", headers=owner,
                       json={"analysis_ids": ids[:1]}).status_code == 400


def test_other_users_documents_are_hidden(client):
    _, ids = _setup(client)
    other = auth(token_for(client, "other@example.com"))
    assert client.get("/geo/documents", headers=other).json()["documents"] == []
    for path in ("ask", "discrepancies", "compare"):
        response = client.post(f"/geo/{path}", headers=other,
                               json={"question": "What is the depth?", "analysis_ids": ids})
        assert response.status_code == 404
    empty = client.post("/geo/ask", headers=other, json={"question": "What is the depth?"}).json()
    assert empty["grounded"] is False


def test_administrator_may_name_any_document(client):
    _, ids = _setup(client)
    admin = auth(token_for(client, "admin@example.com"))
    response = client.post("/geo/compare", headers=admin, json={"analysis_ids": ids})
    assert response.status_code == 200
