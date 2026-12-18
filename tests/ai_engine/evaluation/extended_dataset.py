"""Extended evaluation dataset: 50 questions across all intents.

The 20-question dataset in tests/ai_engine/retrieval/evaluation/dataset.py
was for retrieval quality. This dataset is for end-to-end evaluation:
each question has an intent label so the evaluation can group results.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EvalQuestion:
    question: str
    intent: str


EXTENDED_DATASET: tuple[EvalQuestion, ...] = (
    # Marriage (5)
    EvalQuestion("When will I get married?", "marriage_analysis"),
    EvalQuestion("How will my love life be?", "marriage_analysis"),
    EvalQuestion("What does Venus in the 7th house mean?", "marriage_analysis"),
    EvalQuestion("What does the 7th house govern?", "marriage_analysis"),
    EvalQuestion("Is my D9 chart favorable for marriage?", "marriage_analysis"),
    # Career (5)
    EvalQuestion("How will my career develop?", "career_analysis"),
    EvalQuestion("What does the 10th house represent?", "career_analysis"),
    EvalQuestion("What does Saturn in the 10th house mean?", "career_analysis"),
    EvalQuestion("When is a good time to change jobs?", "career_analysis"),
    EvalQuestion("What does my D10 chart say about career?", "career_analysis"),
    # Dasha (5)
    EvalQuestion("What is happening in my current Mahadasha?", "dasha_analysis"),
    EvalQuestion("What is my Antardasha period?", "dasha_analysis"),
    EvalQuestion("What does the Jupiter Mahadasha mean?", "dasha_analysis"),
    EvalQuestion("When will my Rahu Mahadasha end?", "dasha_analysis"),
    EvalQuestion("How does my current dasha affect my career?", "dasha_analysis"),
    # Planet analysis (5)
    EvalQuestion("Explain Saturn in my chart.", "planet_analysis"),
    EvalQuestion("What does Jupiter in the 5th house mean?", "planet_analysis"),
    EvalQuestion("What are the effects of the Sun in the 1st house?", "planet_analysis"),
    EvalQuestion("What does Mars in the 10th house indicate?", "planet_analysis"),
    EvalQuestion("What does the Moon in my chart mean?", "planet_analysis"),
    # Yogas and doshas (5)
    EvalQuestion("Do I have Raj Yoga?", "yoga_analysis"),
    EvalQuestion("Do I have Kaal Sarp Dosha?", "yoga_analysis"),
    EvalQuestion("What is a Dhana Yoga?", "yoga_analysis"),
    EvalQuestion("Do I have Manglik Dosha?", "yoga_analysis"),
    EvalQuestion("What are the important yogas in my chart?", "yoga_analysis"),
    # Transits (5)
    EvalQuestion("What are my current transits?", "transit_analysis"),
    EvalQuestion("How will the Saturn transit affect me?", "transit_analysis"),
    EvalQuestion("What does Jupiter's transit mean for me?", "transit_analysis"),
    EvalQuestion("When will Saturn transit my 10th house?", "transit_analysis"),
    EvalQuestion("Is the current Rahu transit favorable?", "transit_analysis"),
    # Yearly forecast (5)
    EvalQuestion("What should I expect next year?", "yearly_forecast"),
    EvalQuestion("What is in store for 2027?", "yearly_forecast"),
    EvalQuestion("How will 2026 be for me?", "yearly_forecast"),
    EvalQuestion("What does this year hold?", "yearly_forecast"),
    EvalQuestion("Will this year be favorable for marriage?", "yearly_forecast"),
    # General (5)
    EvalQuestion("Tell me about my chart.", "general_question"),
    EvalQuestion("What is the significance of the ascendant?", "general_question"),
    EvalQuestion("What is the role of the Moon in the chart?", "general_question"),
    EvalQuestion("What are Nakshatras?", "general_question"),
    EvalQuestion("What is the meaning of the 4th house?", "general_question"),
    # Additional variety (10)
    EvalQuestion("Meri shaadi kab hogi?", "marriage_analysis"),
    EvalQuestion("Naukri kab lagegi?", "career_analysis"),
    EvalQuestion("Abhi kaun sa dasha chal raha hai?", "dasha_analysis"),
    EvalQuestion("Shani ka prabhav kya hai?", "planet_analysis"),
    EvalQuestion("Do I have any important doshas?", "yoga_analysis"),
    EvalQuestion("What is the effect of Rahu in the 1st house?", "planet_analysis"),
    EvalQuestion("What does the 8th house represent?", "general_question"),
    EvalQuestion("What is the significance of the 5th house?", "general_question"),
    EvalQuestion("What does Venus in the 7th house mean?", "marriage_analysis"),
    EvalQuestion("How will the Saturn transit affect my career?", "transit_analysis"),
)