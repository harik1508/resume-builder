import io
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.units import inch
from reportlab.lib import colors
from html import escape

# --- Utility Functions ---
def clean_text(text):
    if not isinstance(text, str): return ''
    return escape(text.strip())

def clean_list(items):
    if not isinstance(items, list): return []
    return [clean_text(item) for item in items if item and item.strip()]

# --- Main Build Function ---
def build(resume_data: dict):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        rightMargin=0.6*inch,
        leftMargin=0.6*inch,
        topMargin=0.5*inch,
        bottomMargin=0.5*inch
    )

    styles = getSampleStyleSheet()

    # --- Header Styles ---
    styles.add(ParagraphStyle(
        name='Name', fontName='Helvetica-Bold', fontSize=22,
        alignment=TA_LEFT, spaceAfter=20, textColor=colors.HexColor("#111827")
    ))
    styles.add(ParagraphStyle(
        name='Headline', fontName='Helvetica', fontSize=10,
        alignment=TA_LEFT, spaceAfter=6, textColor=colors.HexColor("#374151")
    ))
    styles.add(ParagraphStyle(
        name='Contact', fontName='Helvetica', fontSize=9,
        alignment=TA_LEFT, spaceAfter=12, textColor=colors.HexColor("#4B5563")
    ))

    # --- Section Headers ---
    styles.add(ParagraphStyle(
        name='SectionHead', fontName='Helvetica-Bold', fontSize=9,
        spaceBefore=8, spaceAfter=4, textColor=colors.HexColor("#111827"),
        textTransform='uppercase', leading=11, letterSpacing=1.2
    ))

    # --- Job / Project Entries ---
    styles.add(ParagraphStyle(
        name='JobTitle', fontName='Helvetica-Bold', fontSize=10,
        spaceAfter=1, leading=11
    ))
    styles.add(ParagraphStyle(
        name='JobInfo', fontName='Helvetica-Oblique', fontSize=8.5,
        spaceAfter=3, leading=11, textColor=colors.HexColor("#4B5563")
    ))

    # --- Bullets with Hanging Indent ---
    styles.add(ParagraphStyle(
        name='ResumeBullet', parent=styles['Normal'],
        leftIndent=16, bulletIndent=8,
        spaceAfter=1, fontSize=8.5, leading=10.5
    ))

    # --- Other Sections ---
    styles.add(ParagraphStyle(
        name='Summary', parent=styles['Normal'], fontSize=9,
        spaceAfter=10, leading=11
    ))
    styles.add(ParagraphStyle(
        name='SkillsContent', parent=styles['Normal'], fontSize=8.5,
        spaceAfter=6, leading=10.5
    ))

    story = []

    # --- HEADER ---
    contact = resume_data.get('contact_info', {})
    story.append(Paragraph(clean_text(contact.get('name', 'NAME NOT FOUND')), styles['Name']))

    if resume_data.get('headline'):
        story.append(Paragraph(clean_text(resume_data.get('headline')).upper(), styles['Headline']))

    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#D1D5DB"),
                            spaceBefore=4, spaceAfter=6))

    contact_parts = [clean_text(contact.get(k)) for k in ['location', 'phone', 'email']]
    story.append(Paragraph(" • ".join(filter(None, contact_parts)), styles['Contact']))

    # --- SUMMARY ---
    if resume_data.get('summary'):
        story.append(Paragraph("Summary", styles['SectionHead']))
        story.append(Paragraph(clean_text(resume_data.get('summary')), styles['Summary']))

    # --- SKILLS ---
    skills = resume_data.get('skills', {})
    if skills and (skills.get('technical_skills') or skills.get('soft_skills')):
        story.append(Paragraph("Skills", styles['SectionHead']))
        if skills.get('technical_skills'):
            story.append(Paragraph(f"<b>Technical:</b> {', '.join(clean_list(skills['technical_skills']))}", styles['SkillsContent']))
        if skills.get('soft_skills'):
            story.append(Paragraph(f"<b>Soft:</b> {', '.join(clean_list(skills['soft_skills']))}", styles['SkillsContent']))
        story.append(Spacer(1, 4))

    # --- EXPERIENCE ---
    if resume_data.get('experience'):
        story.append(Paragraph("Experience", styles['SectionHead']))
        for job in resume_data['experience']:
            entry_parts = []
            entry_parts.append(Paragraph(clean_text(job.get('role', '')), styles['JobTitle']))
            job_info_line = f"<i>{clean_text(job.get('company', ''))}</i> | {clean_text(job.get('dates', ''))}"
            entry_parts.append(Paragraph(job_info_line, styles['JobInfo']))
            for duty in clean_list(job.get('duties', [])):
                entry_parts.append(Paragraph(clean_text(duty), styles['ResumeBullet'], bulletText="•"))
            entry_parts.append(Spacer(1, 6))
            story.append(KeepTogether(entry_parts))

    # --- PROJECTS ---
    if resume_data.get('projects'):
        story.append(Paragraph("Projects", styles['SectionHead']))
        for proj in resume_data['projects']:
            entry_parts = []
            entry_parts.append(Paragraph(clean_text(proj.get('name', '')), styles['JobTitle']))
            for desc in clean_list(proj.get('description', [])):
                entry_parts.append(Paragraph(clean_text(desc), styles['ResumeBullet'], bulletText="•"))
            entry_parts.append(Spacer(1, 6))
            story.append(KeepTogether(entry_parts))

    # --- EDUCATION ---
    if resume_data.get('education'):
        story.append(Paragraph("Education", styles['SectionHead']))
        for edu in resume_data['education']:
            entry_parts = []
            edu_line = f"<b>{clean_text(edu.get('degree', ''))}</b>, {clean_text(edu.get('university', ''))}"
            entry_parts.append(Paragraph(edu_line, styles['JobTitle']))
            entry_parts.append(Paragraph(clean_text(edu.get('dates', '')), styles['JobInfo']))
            entry_parts.append(Spacer(1, 6))
            story.append(KeepTogether(entry_parts))

    # --- BUILD DOCUMENT ---
    doc.build(story)
    return buffer.getvalue()
