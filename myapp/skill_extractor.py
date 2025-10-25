# utils/skill_extractor.py
import re

SKILL_KEYWORDS = [
    'Python', 'SQL', 'Excel', 'Power BI', 'Tableau', 'R', 'Pandas', 'NumPy',
    'Data Analysis', 'Data Cleaning', 'Machine Learning', 'Statistics',
    'Communication', 'Problem Solving', 'Time Management',
    'Teaching', 'Curriculum Design', 'Lesson Planning'
]

def extract_skills(text):
    found_skills = []
    for skill in SKILL_KEYWORDS:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text, re.IGNORECASE):
            found_skills.append(skill)
    return found_skills