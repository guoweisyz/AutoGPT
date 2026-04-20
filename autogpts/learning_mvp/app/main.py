from datetime import date

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from . import engine, models, schemas, seed
from .auth import create_token, hash_password, parse_token, verify_password
from .config import settings
from .database import Base, engine as db_engine, get_db

Base.metadata.create_all(bind=db_engine)

app = FastAPI(title=settings.app_name, version="0.2.0")
security = HTTPBearer(auto_error=False)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")


@app.on_event("startup")
def on_startup():
    db = next(get_db())
    try:
        seed.seed_if_empty(db)
    finally:
        db.close()




@app.get("/")
def frontend_home():
    return FileResponse("frontend/index.html")


@app.get("/healthz")
def healthz():
    return {"status": "ok", "env": settings.app_env}


def get_current_parent(
    creds: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> models.Parent:
    if not creds:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing auth token")
    parent_id = parse_token(creds.credentials)
    if not parent_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid auth token")
    parent = db.query(models.Parent).filter_by(id=parent_id).first()
    if not parent:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="parent not found")
    return parent


@app.post("/api/v1/auth/register", response_model=schemas.TokenOut)
def register_parent(payload: schemas.ParentRegisterIn, db: Session = Depends(get_db)):
    existed = db.query(models.Parent).filter_by(phone=payload.phone).first()
    if existed:
        raise HTTPException(status_code=409, detail="phone already registered")
    parent = models.Parent(phone=payload.phone, password_hash=hash_password(payload.password))
    db.add(parent)
    db.commit()
    db.refresh(parent)
    return {"access_token": create_token(parent.id)}


@app.post("/api/v1/auth/login", response_model=schemas.TokenOut)
def login_parent(payload: schemas.ParentLoginIn, db: Session = Depends(get_db)):
    parent = db.query(models.Parent).filter_by(phone=payload.phone).first()
    if not parent or not verify_password(payload.password, parent.password_hash):
        raise HTTPException(status_code=401, detail="invalid credentials")
    return {"access_token": create_token(parent.id)}


@app.post("/api/v1/students", response_model=schemas.StudentOut)
def create_student(
    payload: schemas.StudentCreate,
    current_parent: models.Parent = Depends(get_current_parent),
    db: Session = Depends(get_db),
):
    student = models.Student(parent_id=current_parent.id, nickname=payload.nickname)
    db.add(student)
    db.commit()
    db.refresh(student)
    for subject in ("math", "english"):
        db.add(models.SubjectLevel(student_id=student.id, subject=subject, level=1, confidence=0.6))
    db.commit()
    return student


@app.post("/api/v1/assessment/start", response_model=schemas.AssessmentStartOut)
def assessment_start(student_id: int, db: Session = Depends(get_db), _: models.Parent = Depends(get_current_parent)):
    student = db.query(models.Student).filter_by(id=student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="student not found")

    snapshot = {}
    for subject in ("math", "english"):
        qids = [q.id for q in db.query(models.Question).filter_by(subject=subject).limit(3).all()]
        snapshot[subject] = qids
    return {"student_id": student_id, "subjects": ["math", "english"], "questions": snapshot}


@app.post("/api/v1/assessment/submit")
def assessment_submit(
    payload: schemas.AssessmentSubmitIn,
    db: Session = Depends(get_db),
    _: models.Parent = Depends(get_current_parent),
):
    level = engine.level_from_correct_rate(payload.correct_rate)
    record = db.query(models.SubjectLevel).filter_by(student_id=payload.student_id, subject=payload.subject).first()
    if not record:
        record = models.SubjectLevel(student_id=payload.student_id, subject=payload.subject, level=level, confidence=0.7)
        db.add(record)
    else:
        record.level = level
        record.confidence = 0.7
    db.commit()
    return {"student_id": payload.student_id, "subject": payload.subject, "level": level}


@app.get("/api/v1/learning-plan/today", response_model=schemas.DailyPlanOut)
def learning_plan_today(
    student_id: int,
    subject: str,
    limit: int = Query(default=10, ge=5, le=30),
    db: Session = Depends(get_db),
    _: models.Parent = Depends(get_current_parent),
):
    questions = engine.generate_daily_plan(db, student_id, subject, total_questions=limit)
    return {
        "student_id": student_id,
        "subject": subject,
        "total_questions": len(questions),
        "items": [{"question_id": q.id, "subject": q.subject, "level": q.level, "kp_id": q.kp_id} for q in questions],
    }


@app.post("/api/v1/practice/submit-answer", response_model=schemas.SubmitAnswerOut)
def submit_answer(payload: schemas.SubmitAnswerIn, db: Session = Depends(get_db)):
    question = db.query(models.Question).filter_by(id=payload.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="question not found")

    correct = question.answer.strip().lower() == payload.answer.strip().lower()

    mastery = (
        db.query(models.Mastery)
        .filter_by(student_id=payload.student_id, subject=question.subject, kp_id=question.kp_id)
        .first()
    )
    if not mastery:
        mastery = models.Mastery(student_id=payload.student_id, subject=question.subject, kp_id=question.kp_id, mastery_score=30)
        db.add(mastery)
        db.flush()

    before = mastery.mastery_score
    speed = engine.calc_speed_score(payload.time_spent)
    after = engine.update_mastery(before, correct, speed, payload.used_hint)
    mastery.mastery_score = after

    db.add(
        models.PracticeRecord(
            student_id=payload.student_id,
            subject=question.subject,
            question_id=question.id,
            is_correct=correct,
            time_spent=payload.time_spent,
            used_hint=payload.used_hint,
        )
    )

    ai_explanation = "回答正确，继续保持！" if correct else "这题建议先拆步骤：先找已知条件，再代入计算。"

    if not correct:
        db.add(models.WrongBookEntry(student_id=payload.student_id, question_id=question.id, kp_id=question.kp_id))
        engine.schedule_reviews(db, payload.student_id, question.id)

    db.commit()
    return {
        "correct": correct,
        "mastery_before": before,
        "mastery_after": after,
        "ai_explanation": ai_explanation,
    }


@app.get("/api/v1/review/today", response_model=schemas.ReviewOut)
def review_today(
    student_id: int,
    due_date: date | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    if due_date is None:
        due_date = date.today()

    ids = [
        r.question_id
        for r in db.query(models.ReviewSchedule)
        .filter_by(student_id=student_id, completed=False)
        .filter(models.ReviewSchedule.due_date <= due_date)
        .limit(limit)
        .all()
    ]
    return {"student_id": student_id, "due_date": due_date, "question_ids": ids}


@app.get("/api/v1/parent/weekly-report", response_model=schemas.WeeklyReportOut)
def parent_weekly_report(
    student_id: int,
    db: Session = Depends(get_db),
    _: models.Parent = Depends(get_current_parent),
):
    report = engine.weekly_report(db, student_id)
    return {"student_id": student_id, **report}
