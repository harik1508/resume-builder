import google.generativeai as genai
import spacy
from collections import Counter
import json
import asyncio

# --- Load NLP model ---
try:
    nlp = spacy.load("en_core_web_lg")
    print("✅ spaCy NLP model (lg) is online.")
except OSError:
    print("⚠️ spaCy model not found. Downloading...")
    spacy.cli.download("en_core_web_lg")
    nlp = spacy.load("en_core_web_lg")
    print("✅ spaCy NLP model (lg) is now online.")

# --- Text Analysis Functions ---
def analyze_job_description(text: str):
    doc = nlp(text)
    keywords = [
        token.lemma_.lower() for token in doc 
        if not token.is_stop and not token.is_punct and token.pos_ in ['NOUN', 'PROPN', 'ADJ']
    ]
    return Counter(keywords).most_common(50), [sent.text for sent in doc.sents]

# --- AI-Powered Content Generation & Enhancement ---

async def run_strategic_analysis_async(company_info: str, job_description: str, model: genai.GenerativeModel):
    # This prompt now includes the job title extraction as part of its core mandate.
    prompt_template = """
    You are a Principal Career Strategist at a top-tier executive search firm. Your job is to deconstruct a role profile and company context to formulate a winning application strategy.

    INPUT DATA:
    Company Context (Scraped from their website): {company_info}
    Target Role Profile (Job Description): {job_description}

    COGNITIVE WORKFLOW:
    1.  **Analyze Company Culture:** Based on the company context, infer their cultural fingerprint. Are they fast-paced, innovative, data-driven, formal, mission-oriented?
    2.  **Infer Implicit Needs:** Read between the lines of the job description. What is the core business problem they are trying to solve with this hire? (e.g., "They need to scale a legacy system," "They are launching a new product and need a founding engineer," "Their user engagement is low and they need a UX-focused developer").
    3.  **Determine True Seniority:** Based on keywords like "own," "lead," "support," "assist," determine the true seniority and expected level of autonomy for this role.
    4.  **Extract Job Title:** Identify and extract the specific job title from the job description (e.g., "Senior Software Engineer", "Product Manager").

    FINAL OUTPUT MANDATE:
    Your entire response MUST be a single, raw, perfectly-formed JSON object. Do not include any other text or explanations. The structure is absolute:

    {{
      "inferred_culture": "A one-sentence summary of the company's culture.",
      "business_problem": "A one-sentence summary of the core business problem this role solves.",
      "true_seniority": "e.g., Senior, Mid-Level, Junior, Lead",
      "extracted_job_title": "The specific job title identified in the description."
    }}
    """
    prompt = prompt_template.format(company_info=company_info, job_description=job_description)
    try:
        response = await model.generate_content_async(prompt)
        clean_json_str = response.text.strip().replace('```json', '').replace('```', '')
        return json.loads(clean_json_str)
    except (json.JSONDecodeError, AttributeError, ValueError) as e:
        print(f"Error decoding strategic analysis JSON: {e}")
        return {
            "inferred_culture": "Analysis failed.",
            "business_problem": "Analysis failed.",
            "true_seniority": "Analysis failed.",
            "extracted_job_title": "Analysis failed."
        }

# ### G.E.M.I.N.I. OVERHAUL ### - New, intelligent skill categorization
async def categorize_skills_async(skills: dict, job_description: str, model: genai.GenerativeModel):
    prompt_template = """
    You are a skill categorization expert for a resume building system. Your task is to process a list of raw skills and a job description, then return a clean, de-duplicated, and categorized list of skills.

    INPUT DATA:
    Raw Skills JSON: {skills_json}
    Job Description for context: {job_description}

    COGNITIVE WORKFLOW:
    1.  **Aggregate:** Combine all skills from the raw JSON into a single master list.
    2.  **De-duplicate:** Remove any duplicate skills, treating variations like "Node.js" and "NodeJS" as the same.
    3.  **Analyze Context:** Use the job description to understand which skills are most relevant.
    4.  **Categorize:** Group the cleaned skills into exactly two categories: "Technical Skills" (programming languages, frameworks, tools, databases) and "Soft Skills" (communication, leadership, teamwork, problem-solving).
    5.  **Filter Noise:** Discard any irrelevant keywords or phrases that are not actual professional skills (e.g., "requirements", "Code Development", "Qualifications Required", "a basic aptitude").

    FINAL OUTPUT MANDATE:
    Your entire response MUST be a single, raw, perfectly-formed JSON object. Do not include any other text, explanations, or markdown. The structure is absolute and must only contain these two keys:

    {{
      "technical_skills": ["Skill A", "Skill B", "Skill C"],
      "soft_skills": ["Skill D", "Skill E"]
    }}
    """
    skills_json_str = json.dumps(skills)
    prompt = prompt_template.format(skills_json=skills_json_str, job_description=job_description)
    try:
        response = await model.generate_content_async(prompt)
        clean_json_str = response.text.strip().replace('```json', '').replace('```', '')
        return json.loads(clean_json_str)
    except (json.JSONDecodeError, AttributeError, ValueError) as e:
        print(f"Error decoding categorized skills JSON: {e}")
        # Fallback to a simpler, less ideal structure if AI fails
        return {"technical_skills": skills.get("technical_skills", []), "soft_skills": skills.get("soft_skills", [])}


async def rewrite_experience_bullets_async(original_duties: list, job_description_keywords: list, model: genai.GenerativeModel):
    prompt_template = """
    You are a resume writing expert. Rewrite the following list of professional experiences to be more impactful and results-oriented.
    Incorporate the most relevant keywords from the provided list naturally.
    Return a raw JSON array of strings, where each string is a rewritten bullet point.
    
    ORIGINAL DUTIES:
    {original_duties}

    KEYWORDS:
    {keywords}

    Your response must be only the JSON array.
    """
    prompt = prompt_template.format(original_duties=original_duties, keywords=job_description_keywords)
    try:
        response = await model.generate_content_async(prompt)
        clean_json_str = response.text.strip().replace('```json', '').replace('```', '')
        rewritten = json.loads(clean_json_str)
        return rewritten if isinstance(rewritten, list) else original_duties
    except (json.JSONDecodeError, AttributeError, ValueError):
        return original_duties

