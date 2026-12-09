"""API tests for the web version.

Run from the project root:

    python -m pytest web/test_api.py -q
    python -m pytest -q
"""

import csv
import io

from fastapi.testclient import TestClient

from web.app import create_app


def make_client(seed: bool = True) -> TestClient:
    return TestClient(create_app(seed=seed))


def sample_course(**overrides):
    course = {
        "code": "CS999",
        "name": "Test Course",
        "teacher": "Dr. Test",
        "room": "Room 1",
        "day": "Monday",
        "time": "08:00",
        "duration": 60,
    }
    course.update(overrides)
    return course


def test_index_page_is_served():
    client = make_client()
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "app.js" in response.text


def test_sample_courses_are_listed():
    response = make_client().get("/api/courses")

    assert response.status_code == 200
    courses = response.json()["courses"]
    assert len(courses) >= 5
    assert {"id", "code", "name", "teacher", "room", "day", "time", "duration"} <= set(courses[0])


def test_add_and_remove_course():
    client = make_client()
    before = len(client.get("/api/courses").json()["courses"])

    created = client.post("/api/courses", json=sample_course())
    assert created.status_code == 201
    course = created.json()["course"]
    assert course["code"] == "CS999"
    assert course["time"] == "08:00"
    assert len(created.json()["courses"]) == before + 1

    deleted = client.delete(f"/api/courses/{course['id']}")
    assert deleted.status_code == 200
    assert len(deleted.json()["courses"]) == before
    assert client.delete(f"/api/courses/{course['id']}").status_code == 404


def test_rejects_invalid_courses():
    client = make_client()

    assert client.post("/api/courses", json=sample_course(day="Funday")).status_code == 422
    assert client.post("/api/courses", json=sample_course(time="25:00")).status_code == 422
    assert client.post("/api/courses", json=sample_course(duration=50)).status_code == 422
    assert client.post("/api/courses", json=sample_course(name="   ")).status_code == 422


def test_generate_returns_clash_free_week():
    client = make_client()
    response = client.post("/api/generate", json={"algorithm": "greedy"})

    assert response.status_code == 200
    result = response.json()
    stats = result["stats"]
    assert stats["courses_total"] == len(client.get("/api/courses").json()["courses"])
    assert stats["courses_placed"] + stats["courses_left_out"] == stats["courses_total"]
    assert stats["clash_count"] == 0
    assert result["schedule"], "expected at least one scheduled class"

    first = result["schedule"][0]
    assert first["start_label"] < first["end_label"]
    assert first["day"] in {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"}


def test_unknown_algorithm_is_rejected():
    response = make_client().post("/api/generate", json={"algorithm": "quantum"})

    assert response.status_code == 400
    assert "quantum" in response.json()["detail"]


def test_courses_without_candidates_are_reported():
    client = make_client(seed=False)
    for index in range(4):
        created = client.post(
            "/api/courses",
            json=sample_course(code=f"LONG{index}", name=f"Long Class {index}", duration=240),
        )
        assert created.status_code == 201

    result = client.post("/api/generate", json={"algorithm": "greedy"}).json()

    assert result["stats"]["courses_placed"] <= 3
    assert result["stats"]["courses_left_out"] >= 1
    assert result["unscheduled"]
    assert result["unscheduled"][0]["reason"]


def test_export_csv_matches_generated_schedule():
    client = make_client()
    assert client.get("/api/export.csv").status_code == 409

    result = client.post("/api/generate", json={"algorithm": "greedy"}).json()
    response = client.get("/api/export.csv")

    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "attachment" in response.headers["content-disposition"]

    rows = list(csv.reader(io.StringIO(response.text)))
    assert rows[0] == ["Day", "Code", "Course", "Teacher", "Room", "Start", "End"]
    assert len(rows) - 1 == result["stats"]["courses_placed"]


def test_generate_requires_courses():
    client = make_client(seed=False)

    assert client.post("/api/generate", json={"algorithm": "auto"}).status_code == 400
