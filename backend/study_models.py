"""Krishna's Study contracts; kept separate from the other modules' schemas."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class StudyRequest(StrictModel):
    note_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class KeyConcept(StrictModel):
    term: ShortText
    explanation: Text


class Flashcard(StrictModel):
    question: ShortText
    answer: Text
    source_excerpt: Annotated[str, StringConstraints(strip_whitespace=True, min_length=12, max_length=2000)]


class StudyContent(StrictModel):
    summary: Text
    key_concepts: list[KeyConcept] = Field(min_length=3, max_length=10)
    flashcards: list[Flashcard] = Field(min_length=8, max_length=16)

    @model_validator(mode="after")
    def distinct_questions(self):
        questions = [" ".join(card.question.casefold().split()) for card in self.flashcards]
        if len(set(questions)) != len(questions):
            raise ValueError("Flashcard questions must be distinct")
        return self


class StudyResponse(StudyContent):
    note_id: str
    note_title: str


class SampleNote(StrictModel):
    id: str
    title: str
    subject: str
