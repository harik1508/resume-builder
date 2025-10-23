#scoring_engine

import spacy
import json
from pathlib import Path
from typing import Dict, Any

# === NEW: Import the centralized extractor from nlp_core ===
from nlp_core import extract_canonical_skills, nlp

# --- CORE FUNCTIONS ---

def segment_jd(text: str) -> Dict[str, str]:
    """
    Segments a job description into MUST_HAVE, NICE_TO_HAVE, and GENERAL sections.
    """
    segments = {
        "MUST_HAVE": [],
        "NICE_TO_HAVE": [],
        "GENERAL": []
    }
    
    must_have_keywords = ['must have', 'required', 'requirements', 'minimum qualifications']
    nice_to_have_keywords = ['nice to have', 'preferred', 'bonus', 'plus']
    
    current_section = "GENERAL"
    for line in text.lower().split('\n'):
        if any(keyword in line for keyword in must_have_keywords):
            current_section = "MUST_HAVE"
        elif any(keyword in line for keyword in nice_to_have_keywords):
            current_section = "NICE_TO_HAVE"
        
        segments[current_section].append(line)

    return {key: "\n".join(value) for key, value in segments.items()}


def calculate_match_score(resume_text: str, job_description_text: str) -> Dict[str, Any]:
    """
    Orchestrates the matching and scoring process using the imported extractor.
    """
    # 1. Segment the Job Description
    jd_segments = segment_jd(job_description_text)
    
    # 2. Extract skills using the centralized function from nlp_core
    resume_skills = extract_canonical_skills(resume_text)
    
    jd_skills_by_segment = {
        "MUST_HAVE": extract_canonical_skills(jd_segments["MUST_HAVE"]),
        "NICE_TO_HAVE": extract_canonical_skills(jd_segments["NICE_TO_HAVE"]),
        "GENERAL": extract_canonical_skills(jd_segments["GENERAL"])
    }

    # 3. Calculate the weighted score
    weights = {"MUST_HAVE": 10, "NICE_TO_HAVE": 3, "GENERAL": 1}
    
    total_score = 0
    total_possible_score = 0
    matched_skills = set()
    missing_must_have_skills = set()
    analysis_breakdown = {}

    for section, jd_skills in jd_skills_by_segment.items():
        if not jd_skills:
            analysis_breakdown[section.lower()] = {"matched": 0, "total": 0}
            continue

        matches_in_section = resume_skills.intersection(jd_skills)
        matched_skills.update(matches_in_section)
        
        score_for_section = (len(matches_in_section) / len(jd_skills)) * weights[section]
        total_score += score_for_section
        total_possible_score += weights[section]
        
        if section == "MUST_HAVE":
            missing_must_have_skills = jd_skills.difference(resume_skills)

        analysis_breakdown[section.lower()] = {"matched": len(matches_in_section), "total": len(jd_skills)}

    final_score = (total_score / total_possible_score) * 100 if total_possible_score > 0 else 0

    return {
        "match_score": round(final_score, 2),
        "analysis": {
            "matched_skills": sorted(list(matched_skills)),
            "missing_must_have_skills": sorted(list(missing_must_have_skills)),
            "match_breakdown": analysis_breakdown
        }
    }