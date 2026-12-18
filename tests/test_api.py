from datetime import datetime

import pytest

from app import create_app
@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def schedule_payload(arrival="08:30", departure="16:30"):
    return [
        {"weekday": day, "arrival_time": arrival, "departure_time": departure}
        for day in range(7)
    ]


def test_create_school_and_student(client):
    school_response = client.post("/school", json={"name": "École A"})
    assert school_response.status_code == 201
    assert school_response.json == {"id": 1, "name": "École A"}

    student_response = client.post(
        "/school/1/student",
        json={"name": "Martin", "first_name": "Léa", "schedules": schedule_payload()},
    )
    assert student_response.status_code == 201
    assert student_response.json["first_name"] == "Léa"
    assert len(student_response.json["schedules"]) == 7


def test_bad_student_payload_and_unknown_school_return_json_errors(client):
    invalid = client.post(
        "/school/1/student",
        json={"name": "Martin", "first_name": "Léa", "schedules": []},
    )
    assert invalid.status_code == 404
    assert invalid.json == {"error": "school not found"}

    client.post("/school", json={"name": "École A"})
    invalid = client.post(
        "/school/1/student",
        json={"name": "Martin", "first_name": "Léa", "schedules": []},
    )
    assert invalid.status_code == 400
    assert "error" in invalid.json


def test_presence_boundaries_and_empty_school(client):
    client.post("/school", json={"name": "École A"})
    client.post(
        "/school/1/student",
        json={"name": "Martin", "first_name": "Léa", "schedules": schedule_payload()},
    )

    student_service = client.application.extensions["student_service"]
    students = client.application.extensions["school_service"]
    assert students.get_school(1) is not None
    assert student_service.students_at_school(1, datetime(2026, 1, 7, 8, 30))
    assert not student_service.students_at_school(1, datetime(2026, 1, 7, 16, 30))
    assert student_service.students_outside_school(1, datetime(2026, 1, 7, 16, 30))

    inside = client.get("/school/1/in")
    outside = client.get("/school/1/out")
    assert inside.status_code == outside.status_code == 200
    assert inside.json["count"] + outside.json["count"] == 1

    response = client.get("/school/999/in")
    assert response.status_code == 404
    assert response.is_json
