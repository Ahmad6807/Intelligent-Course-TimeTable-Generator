"""FastAPI application for the browser version of the timetable generator."""

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from utils.constants import DAYS_OF_WEEK
from utils.time_utils import minutes_to_time, time_to_minutes
from web.service import ALGORITHMS, result_to_csv, solve_week
from web.store import CourseStore

STATIC_DIR = Path(__file__).resolve().parent / "static"


class CourseIn(BaseModel):
    code: str = Field(..., min_length=1, max_length=20)
    name: str = Field(..., min_length=1, max_length=80)
    teacher: str = Field(..., min_length=1, max_length=80)
    room: str = Field(..., min_length=1, max_length=40)
    day: str
    time: str
    duration: int = Field(..., ge=30, le=240)

    @field_validator("code", "name", "teacher", "room")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty.")
        return value

    @field_validator("day")
    @classmethod
    def known_day(cls, value: str) -> str:
        if value not in DAYS_OF_WEEK:
            raise ValueError(f"Day must be one of: {', '.join(DAYS_OF_WEEK)}.")
        return value

    @field_validator("time")
    @classmethod
    def valid_time(cls, value: str) -> str:
        return minutes_to_time(time_to_minutes(value))

    @field_validator("duration")
    @classmethod
    def quarter_hours(cls, value: int) -> int:
        if value % 15 != 0:
            raise ValueError("Duration must be a multiple of 15 minutes.")
        return value


class GenerateIn(BaseModel):
    algorithm: str = "auto"


def create_app(seed: bool = True) -> FastAPI:
    app = FastAPI(
        title="Intelligent Course Timetable Generator",
        description="JSON API around the project's existing timetable solvers.",
        version="1.0.0",
    )
    app.state.store = CourseStore(seed=seed)

    @app.get("/api/courses")
    def list_courses():
        return {"courses": app.state.store.list()}

    @app.post("/api/courses", status_code=201)
    def add_course(course: CourseIn):
        created = app.state.store.add(course.model_dump())
        return {"course": created, "courses": app.state.store.list()}

    @app.delete("/api/courses/{course_id}")
    def delete_course(course_id: str):
        if not app.state.store.remove(course_id):
            raise HTTPException(status_code=404, detail="Course not found.")
        return {"courses": app.state.store.list()}

    @app.delete("/api/courses")
    def clear_courses():
        app.state.store.clear()
        return {"courses": []}

    @app.post("/api/courses/samples")
    def load_samples():
        app.state.store.load_samples()
        return {"courses": app.state.store.list()}

    @app.get("/api/algorithms")
    def list_algorithms():
        return {"algorithms": ALGORITHMS}

    @app.post("/api/generate")
    def generate(payload: Optional[GenerateIn] = None):
        algorithm = (payload.algorithm if payload else "auto") or "auto"
        known = {item["id"] for item in ALGORITHMS}
        if algorithm not in known:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown algorithm '{algorithm}'. Choose one of: {', '.join(sorted(known))}.",
            )
        courses = app.state.store.list()
        if not courses:
            raise HTTPException(status_code=400, detail="Add at least one course before generating.")
        result = solve_week(courses, algorithm)
        app.state.store.last_result = result
        return result

    @app.get("/api/result")
    def last_result():
        result = app.state.store.last_result
        if result is None:
            raise HTTPException(status_code=404, detail="No timetable has been generated yet.")
        return result

    @app.get("/api/export.csv")
    def export_csv():
        result = app.state.store.last_result
        if result is None:
            raise HTTPException(status_code=409, detail="Generate a timetable before downloading it.")
        csv_text = result_to_csv(result)
        return Response(
            content=csv_text,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="timetable.csv"'},
        )

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/")
    def index():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon():
        return Response(status_code=204)

    return app


app = create_app()
