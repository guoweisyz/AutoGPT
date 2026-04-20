from sqlalchemy.orm import Session

from . import models


SEED_KPS = [
    ("math", "两位数加减", 2),
    ("math", "四则混合", 4),
    ("math", "分数基础", 5),
    ("english", "高频词汇", 2),
    ("english", "一般现在时", 3),
    ("english", "短文阅读", 4),
]

SEED_QUESTIONS = [
    ("math", "24 + 18 = ?", "42", 2, 1),
    ("math", "(8 + 4) * 2 = ?", "24", 4, 2),
    ("math", "1/2 + 1/4 = ?", "3/4", 5, 3),
    ("english", "Choose: I ___ a student. (am/is)", "am", 2, 4),
    ("english", "He ___ to school every day. (go/goes)", "goes", 3, 5),
    ("english", "Read and answer: Tom has a dog. What does Tom have?", "a dog", 4, 6),
]


def seed_if_empty(db: Session):
    if db.query(models.KnowledgePoint).count() > 0:
        return

    for subject, name, level in SEED_KPS:
        db.add(models.KnowledgePoint(subject=subject, name=name, level=level))
    db.flush()

    for subject, content, answer, level, kp_id in SEED_QUESTIONS:
        db.add(models.Question(subject=subject, content=content, answer=answer, level=level, kp_id=kp_id))

    db.commit()
