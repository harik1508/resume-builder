import os
import json
import io
import re ## J.A.R.V.I.S. Update: Imported for layout detection.
from dotenv import load_dotenv
import google.generativeai as genai
from unstructured.partition.auto import partition
from pathlib import Path
import asyncio
import importlib
import fitz  # PyMuPDF ## J.A.R.V.I.S. Update: Imported for fast PDF parsing.

from pydantic_settings import BaseSettings
from typing import List, Dict, Any, Optional
import aiofiles
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import StreamingResponse
from pydantic import BaseModel
from nlp_core import (
    analyze_job_description,
    rewrite_experience_bullets_async,
    run_strategic_analysis_async,
    categorize_skills_async
)

# --- INITIALIZATION ---
load_dotenv()
app = FastAPI(title="Vanguard Resume Architect API - Definitive")
BASE_DIR = Path(__file__).resolve().parent

# --- Centralized Configuration ---
class Settings(BaseSettings):
    google_api_key: str
    cors_origins: str = "http://localhost:5173"
    class Config:
        env_file = ".env"
        env_file_encoding = 'utf-8'
settings = Settings()

# --- CORS Configuration ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(','),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Models ---
class ResumeData(BaseModel):
    contact_info: Dict[str, Any]
    skills: Dict[str, List[str]]
    summary: Optional[str] = None
    experience: Optional[List[Dict[str, Any]]] = None
    projects: Optional[List[Dict[str, Any]]] = None
    education: Optional[List[Dict[str, Any]]] = None
    headline: Optional[str] = None

class ATSBuildRequest(BaseModel):
    resume_data: ResumeData
    job_description: str
    template_name: str = 'classic'

class StrategicAnalysisRequest(BaseModel):
    company_info: str
    job_description: str

# --- Dependency for Generative Model ---
def get_generative_model():
    if not settings.google_api_key:
        raise HTTPException(status_code=503, detail="Google API Key not configured.")
    try:
        genai.configure(api_key=settings.google_api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        return model
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Could not configure Google AI: {e}")

## J.A.R.V.I.S. Update: New helper function to detect complex layouts.
def detect_multi_column_layout(text: str, threshold: int = 5) -> bool:
    """
    A simple heuristic to detect a multi-column layout from raw text.
    It checks for multiple lines that contain significant text separated by a large gap.
    """
    # Regex to find a pattern of: (some text) (at least 10 spaces) (some text)
    multi_column_pattern = re.compile(r'\S.*\s{10,}.*\S')
    lines = text.split('\n')
    detected_lines = 0
    for line in lines:
        if multi_column_pattern.search(line):
            detected_lines += 1
    return detected_lines >= threshold

# --- API ENDPOINTS ---
@app.get("/")
async def root():
    return {"message": "Vanguard Definitive Backend is online."}

## J.A.R.V.I.S. Update: The /parse-resume endpoint is now fully replaced with the conditional logic.
@app.post("/parse-resume")
async def parse_resume(
    resume_file: UploadFile = File(...),
    model: genai.GenerativeModel = Depends(get_generative_model)
):
    try:
        raw_text = ""
        file_bytes = await resume_file.read()
        await resume_file.seek(0) # Reset file pointer for potential reuse

        # Conditional Strategy: Check if the file is a PDF
        if resume_file.content_type == 'application/pdf' or resume_file.filename.lower().endswith('.pdf'):
            # It's a PDF, attempt the fast path with Fitz
            try:
                doc = fitz.open(stream=file_bytes, filetype="pdf")
                pdf_text = ""
                for page in doc:
                    pdf_text += page.get_text()
                doc.close()

                # Analyze the extracted text for layout complexity
                if not detect_multi_column_layout(pdf_text):
                    # Fast path successful: Layout is simple, use Fitz's text
                    raw_text = pdf_text
                else:
                    # Layout is complex, fall back to unstructured for better parsing
                    raw_text = None # Signal for fallback
            except Exception:
                raw_text = None # Fitz failed, fall back
        
        # Fallback Path: Use unstructured for non-PDFs or complex PDFs
        if raw_text is None or not raw_text:
            elements = partition(file=io.BytesIO(file_bytes), content_type=resume_file.content_type, strategy="fast")
            raw_text = "\n\n".join([str(el) for el in elements])

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse file: {e}")

    parser_prompt_path = BASE_DIR / 'parser_prompt.txt'
    try:
        async with aiofiles.open(parser_prompt_path, 'r', encoding='utf-8') as f:
            parsing_prompt = (await f.read()).format(raw_text=raw_text)
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="Parser prompt file not found.")

    try:
        response = await model.generate_content_async(parsing_prompt)
        clean_json_str = response.text.strip().replace('```json', '').replace('```', '')
        parsed_resume_data = json.loads(clean_json_str)
        return {"parsed_data": parsed_resume_data, "raw_text": raw_text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI service failed during parsing: {e}")

@app.post("/strategic-analysis")
async def strategic_analysis(
    request: StrategicAnalysisRequest,
    model: genai.GenerativeModel = Depends(get_generative_model)
):
    try:
        analysis_result = await run_strategic_analysis_async(
            company_info=request.company_info,
            job_description=request.job_description,
            model=model
        )
        return analysis_result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Strategic analysis failed: {e}")

@app.post("/build-ats-resume")
async def build_ats_resume(
    request: ATSBuildRequest,
    model: genai.GenerativeModel = Depends(get_generative_model)
):
    try:
        final_resume_data = request.resume_data.dict()
        
        if request.job_description and request.job_description.strip():
            categorized_skills = await categorize_skills_async(
                skills=request.resume_data.skills,
                job_description=request.job_description,
                model=model
            )
            final_resume_data['skills'] = categorized_skills

            weighted_keywords, _ = analyze_job_description(request.job_description)
            top_keywords = [kw for kw, _ in weighted_keywords[:15]]
            
            rewrite_tasks = []
            if final_resume_data.get('experience'):
                for job in final_resume_data.get('experience', []):
                    original_duties = job.get('duties', [])
                    if original_duties:
                        task = rewrite_experience_bullets_async(
                            original_duties=original_duties,
                            job_description_keywords=top_keywords,
                            model=model
                        )
                        rewrite_tasks.append(task)
            
            if rewrite_tasks:
                all_rewritten_duties = await asyncio.gather(*rewrite_tasks)
                rewritten_counter = 0
                if final_resume_data.get('experience'):
                    for i, job_data in enumerate(final_resume_data['experience']):
                        if job_data.get('duties'):
                            job_data['duties'] = all_rewritten_duties[rewritten_counter]
                            rewritten_counter += 1
        
        try:
            template_module = importlib.import_module(f"templates.{request.template_name}_template")
        except ImportError:
            raise HTTPException(status_code=404, detail=f"Template '{request.template_name}' not found.")
        
        pdf_bytes = template_module.build(final_resume_data)

        name = final_resume_data.get('contact_info', {}).get('name', 'resume').replace(' ', '_')
        download_name = f"{name}_{request.template_name}_Resume.pdf"
        
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type='application/pdf',
            headers={'Content-Disposition': f'attachment; filename="{download_name}"'}
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to generate ATS resume: {e}")