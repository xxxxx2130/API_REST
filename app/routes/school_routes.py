from flask import Blueprint, current_app, jsonify, request


school_routes = Blueprint("schools", __name__)


def _json_body() -> dict:
    if not request.is_json:
        raise ValueError("Content-Type must be application/json")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ValueError("request body must be a JSON object")
    return payload


def _school_id(raw_id: str) -> int:
    try:
        school_id = int(raw_id)
    except ValueError as exc:
        raise ValueError("school_id must be a positive integer") from exc
    if school_id < 1:
        raise ValueError("school_id must be a positive integer")
    return school_id


@school_routes.post("/school")
def create_school():
    try:
        payload = _json_body()
        school = current_app.extensions["school_service"].create_school(payload.get("name"))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    return jsonify(school.to_dict()), 201


@school_routes.post("/school/<school_id>/student")
def create_student(school_id: str):
    try:
        parsed_id = _school_id(school_id)
        payload = _json_body()
        student = current_app.extensions["student_service"].create_student(parsed_id, payload)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except LookupError as exc:
        return jsonify(error=str(exc)), 404
    return jsonify(student.to_dict()), 201


@school_routes.get("/school/<school_id>/in")
def students_in(school_id: str):
    return _presence_response(school_id, at_school=True)


@school_routes.get("/school/<school_id>/out")
def students_out(school_id: str):
    return _presence_response(school_id, at_school=False)


def _presence_response(school_id: str, at_school: bool):
    try:
        parsed_id = _school_id(school_id)
        service = current_app.extensions["student_service"]
        students = (
            service.students_at_school(parsed_id)
            if at_school
            else service.students_outside_school(parsed_id)
        )
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except LookupError as exc:
        return jsonify(error=str(exc)), 404
    serialized = [student.to_dict() for student in students]
    return jsonify(count=len(serialized), students=serialized), 200
