from datetime import date

from pydantic import BaseModel, Field


class ParentRegisterIn(BaseModel):
    phone: str
    password: str = Field(min_length=6)


class ParentLoginIn(BaseModel):
    phone: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class StudentCreate(BaseModel):
    nickname: str


class StudentOut(BaseModel):
    id: int
    parent_id: int
    nickname: str

    class Config:
        orm_mode = True


class AssessmentStartOut(BaseModel):
    student_id: int
    subjects: list[str]
    questions: dict[str, list[int]]


class AssessmentSubmitIn(BaseModel):
    student_id: int
    subject: str
    correct_rate: float = Field(ge=0, le=1)


class PlanItem(BaseModel):
    question_id: int
    subject: str
    level: int
    kp_id: int


class DailyPlanOut(BaseModel):
    student_id: int
    subject: str
    total_questions: int
    items: list[PlanItem]


class SubmitAnswerIn(BaseModel):
    student_id: int
    question_id: int
    answer: str
    time_spent: int = Field(ge=1)
    used_hint: bool = False


class SubmitAnswerOut(BaseModel):
    correct: bool
    mastery_before: float
    mastery_after: float
    ai_explanation: str


class ReviewOut(BaseModel):
    student_id: int
    due_date: date
    question_ids: list[int]


class WeeklyReportOut(BaseModel):
    student_id: int
    week_practice_count: int
    accuracy: float
    weak_knowledge_points: list[str]
