import os
from pathlib import Path

os.environ["LEARNING_MVP_DATABASE_URL"] = "sqlite:///./test_learning_mvp.db"
os.environ["LEARNING_MVP_AUTH_SECRET"] = "test-secret-1234567890"

from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


DB_FILE = Path("test_learning_mvp.db")


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def register_and_get_token(client: TestClient) -> str:
    r = client.post("/api/v1/auth/register", json={"phone": "13800000000", "password": "pass1234"})
    assert r.status_code == 200
    return r.json()["access_token"]


def test_healthz_frontend_and_auth_guard():
    with TestClient(app) as client:
        home = client.get("/")
        assert home.status_code == 200
        assert "能力驱动学习平台" in home.text

        health = client.get("/healthz")
        assert health.status_code == 200
        no_auth = client.post("/api/v1/students", json={"nickname": "小明"})
        assert no_auth.status_code == 401


def test_student_assessment_and_plan_flow():
    with TestClient(app) as client:
        token = register_and_get_token(client)
        headers = {"Authorization": f"Bearer {token}"}

        r = client.post("/api/v1/students", json={"nickname": "小明"}, headers=headers)
        assert r.status_code == 200
        student_id = r.json()["id"]

        r = client.post(f"/api/v1/assessment/start?student_id={student_id}", headers=headers)
        assert r.status_code == 200

        r = client.post(
            "/api/v1/assessment/submit",
            json={"student_id": student_id, "subject": "math", "correct_rate": 0.7},
            headers=headers,
        )
        assert r.status_code == 200
        assert r.json()["level"] >= 5

        r = client.get(f"/api/v1/learning-plan/today?student_id={student_id}&subject=math&limit=8", headers=headers)
        assert r.status_code == 200
        assert r.json()["total_questions"] > 0


def test_wrong_answer_generates_review():
    with TestClient(app) as client:
        token = register_and_get_token(client)
        headers = {"Authorization": f"Bearer {token}"}
        r = client.post("/api/v1/students", json={"nickname": "小红"}, headers=headers)
        sid = r.json()["id"]

        plan = client.get(f"/api/v1/learning-plan/today?student_id={sid}&subject=english", headers=headers).json()
        qid = plan["items"][0]["question_id"]

        submit = client.post(
            "/api/v1/practice/submit-answer",
            json={"student_id": sid, "question_id": qid, "answer": "wrong", "time_spent": 45, "used_hint": True},
        )
        assert submit.status_code == 200
        assert submit.json()["correct"] is False

        review = client.get(f"/api/v1/review/today?student_id={sid}")
        assert review.status_code == 200
        assert isinstance(review.json()["question_ids"], list)


def teardown_module():
    if DB_FILE.exists():
        DB_FILE.unlink()
