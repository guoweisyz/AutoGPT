from datetime import date, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from . import models


def calc_speed_score(time_spent: int) -> float:
    if time_spent <= 20:
        return 1.0
    if time_spent <= 40:
        return 0.8
    if time_spent <= 60:
        return 0.6
    return 0.4


def update_mastery(mastery_before: float, correct: bool, speed_score: float, used_hint: bool, weight: float = 1.0) -> float:
    q = 0.7 * int(correct) + 0.2 * speed_score + 0.1 * (1 - int(used_hint))
    lr = 0.12
    mastery_after = mastery_before + 100 * lr * weight * (q - 0.6)
    return max(0.0, min(100.0, round(mastery_after, 2)))


def level_from_correct_rate(correct_rate: float) -> int:
    if correct_rate < 0.2:
        return 1
    if correct_rate < 0.35:
        return 2
    if correct_rate < 0.5:
        return 3
    if correct_rate < 0.65:
        return 4
    if correct_rate < 0.75:
        return 5
    if correct_rate < 0.85:
        return 6
    if correct_rate < 0.93:
        return 7
    return 8


def generate_daily_plan(db: Session, student_id: int, subject: str, total_questions: int = 10):
    subject_level = db.query(models.SubjectLevel).filter_by(student_id=student_id, subject=subject).first()
    if not subject_level:
        subject_level = models.SubjectLevel(student_id=student_id, subject=subject, level=1)
        db.add(subject_level)
        db.commit()

    level = subject_level.level
    n_main = int(total_questions * 0.5)
    n_review = int(total_questions * 0.3)
    n_challenge = total_questions - n_main - n_review

    review_ids = [
        r.question_id
        for r in db.query(models.ReviewSchedule)
        .filter_by(student_id=student_id, completed=False)
        .filter(models.ReviewSchedule.due_date <= date.today())
        .limit(n_review)
        .all()
    ]

    main_questions = (
        db.query(models.Question)
        .filter_by(subject=subject, level=level)
        .order_by(func.random())
        .limit(n_main)
        .all()
    )
    challenge_questions = (
        db.query(models.Question)
        .filter_by(subject=subject, level=min(8, level + 1))
        .order_by(func.random())
        .limit(n_challenge)
        .all()
    )

    review_questions = db.query(models.Question).filter(models.Question.id.in_(review_ids)).all() if review_ids else []

    merged = main_questions + review_questions + challenge_questions

    if len(merged) < total_questions:
        existing_ids = {q.id for q in merged}
        filler_query = db.query(models.Question).filter_by(subject=subject)
        if existing_ids:
            filler_query = filler_query.filter(~models.Question.id.in_(existing_ids))
        fillers = (
            filler_query.order_by(func.random())
            .limit(total_questions - len(merged))
            .all()
        )
        merged.extend(fillers)

    return merged[:total_questions]


def schedule_reviews(db: Session, student_id: int, question_id: int):
    for days in (1, 3, 7):
        db.add(models.ReviewSchedule(student_id=student_id, question_id=question_id, due_date=date.today() + timedelta(days=days)))


def weekly_report(db: Session, student_id: int):
    records = (
        db.query(models.PracticeRecord)
        .filter_by(student_id=student_id)
        .filter(models.PracticeRecord.created_at >= func.datetime("now", "-7 day"))
        .all()
    )
    total = len(records)
    accuracy = round(sum(1 for r in records if r.is_correct) / total, 2) if total else 0.0

    weak_kps = (
        db.query(models.KnowledgePoint.name)
        .join(models.Mastery, models.Mastery.kp_id == models.KnowledgePoint.id)
        .filter(models.Mastery.student_id == student_id, models.Mastery.mastery_score < 60)
        .order_by(models.Mastery.mastery_score.asc())
        .limit(3)
        .all()
    )
    return {
        "week_practice_count": total,
        "accuracy": accuracy,
        "weak_knowledge_points": [w[0] for w in weak_kps],
    }
