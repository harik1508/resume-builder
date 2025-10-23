import io
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.units import inch
from reportlab.lib import colors
from html import escape

def clean_text(text):
    if not isinstance(text, str): 
        return ''
    return escape(text.strip())

def clean_list(items):
    if not isinstance(items, list): 
        return []
    return [clean_text(item) for item in items if item and item.strip()]

def build(resume_data: dict):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        rightMargin=0.5*inch, 
        leftMargin=0.5*inch, 
        topMargin=0.5*inch, 
        bottomMargin=0.5*inch
    )
    
    styles = getSampleStyleSheet()

    # ==== Header styles ====
    styles.add(ParagraphStyle(
        name='Name', fontName='Helvetica-Bold', fontSize=24, alignment=TA_CENTER,
        spaceAfter=16, textColor=colors.HexColor("#1a1a1a")
    ))
    styles.add(ParagraphStyle(
        name='Headline', fontName='Helvetica', fontSize=11, alignment=TA_CENTER,
        spaceBefore=6, spaceAfter=10, textColor=colors.HexColor("#333333")
    ))
    styles.add(ParagraphStyle(
        name='Contact', fontName='Helvetica', fontSize=9, alignment=TA_CENTER,
        spaceBefore=6, spaceAfter=14, textColor=colors.HexColor("#4d4d4d")
    ))

    # ==== Section headers ====
    styles.add(ParagraphStyle(
        name='SectionHead', fontName='Helvetica-Bold', fontSize=10,
        spaceBefore=8, spaceAfter=3, textColor=colors.HexColor("#005f73")
    ))

    # ==== Job/education/project entries ====
    styles.add(ParagraphStyle(
        name='JobTitle', fontName='Helvetica-Bold', fontSize=9.5, spaceAfter=1, leading=11
    ))
    styles.add(ParagraphStyle(
        name='JobDates', fontName='Helvetica', fontSize=8.5, alignment=TA_RIGHT,
        textColor=colors.HexColor("#4d4d4d"), leading=11
    ))

    # ==== Bullet style with proper hanging indent ====
    styles.add(ParagraphStyle(
        name='ResumeBullet',
        parent=styles['Normal'],
        leftIndent=16,        # indentation for wrapped lines
        bulletIndent=8,       # bullet position
        spaceAfter=1,
        fontSize=8.5,
        leading=10.5
    ))

    # ==== Other sections ====
    styles.add(ParagraphStyle(
        name='Summary', parent=styles['Normal'], fontSize=9,
        spaceAfter=8, leading=11
    ))
    styles.add(ParagraphStyle(
        name='SkillsCategory', fontName='Helvetica-Bold', fontSize=9,
        spaceAfter=1, leading=11
    ))
    styles.add(ParagraphStyle(
        name='SkillsContent', parent=styles['Normal'], fontSize=8.5,
        spaceAfter=8, leading=10.5
    ))

    story = []
    
    # ==== HEADER (Name, Headline, Contact) ====
    contact = resume_data.get('contact_info', {})
    story.append(Paragraph(clean_text(contact.get('name', 'NAME NOT FOUND')), styles['Name']))

    if resume_data.get('headline'):
        story.append(Paragraph(clean_text(resume_data.get('headline')).upper(), styles['Headline']))

    # Thin centered line separator
    story.append(HRFlowable(
        width="40%", thickness=0.6, color=colors.HexColor("#666666"),
        spaceBefore=4, spaceAfter=8, hAlign='CENTER'
    ))

    contact_parts = [clean_text(contact.get(k)) for k in ['location', 'phone', 'email']]
    story.append(Paragraph(" | ".join(filter(None, contact_parts)), styles['Contact']))

    # ==== SUMMARY ====
    if resume_data.get('summary'):
        story.append(Paragraph("PROFESSIONAL SUMMARY", styles['SectionHead']))
        story.append(HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#cccccc"), spaceAfter=4))
        story.append(Paragraph(clean_text(resume_data.get('summary')), styles['Summary']))

    # ==== SKILLS ====
    skills = resume_data.get('skills', {})
    if skills and (skills.get('technical_skills') or skills.get('soft_skills')):
        story.append(Paragraph("SKILLS", styles['SectionHead']))
        story.append(HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#cccccc"), spaceAfter=4))
        if skills.get('technical_skills'):
            story.append(Paragraph("Technical Skills", styles['SkillsCategory']))
            story.append(Paragraph(", ".join(clean_list(skills['technical_skills'])), styles['SkillsContent']))
        if skills.get('soft_skills'):
            story.append(Paragraph("Soft Skills", styles['SkillsCategory']))
            story.append(Paragraph(", ".join(clean_list(skills['soft_skills'])), styles['SkillsContent']))
        story.append(Spacer(1, 3))

    # ==== HELPER FUNCTION ====
    def create_entry_header(left_text, right_text):
        p_left = Paragraph(left_text, styles['JobTitle'])
        p_right = Paragraph(right_text, styles['JobDates'])
        return Table(
            [[p_left, p_right]], 
            colWidths=['75%', '25%'], 
            style=[('VALIGN', (0,0), (-1,-1), 'TOP')]
        )

    # ==== EXPERIENCE ====
    if resume_data.get('experience'):
        story.append(Paragraph("PROFESSIONAL EXPERIENCE", styles['SectionHead']))
        story.append(HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#cccccc"), spaceAfter=4))
        for job in resume_data.get('experience', []):
            entry_parts = []
            role_company = f"{clean_text(job.get('role', ''))}, <i>{clean_text(job.get('company', ''))}</i>"
            entry_parts.append(create_entry_header(role_company, clean_text(job.get('dates', ''))))
            entry_parts.append(Spacer(1, 2))
            for duty in clean_list(job.get('duties', [])):
                entry_parts.append(Paragraph(clean_text(duty), styles['ResumeBullet'], bulletText="•"))
            entry_parts.append(Spacer(1, 6))
            story.append(KeepTogether(entry_parts))

    # ==== PROJECTS ====
    if resume_data.get('projects'):
        story.append(Paragraph("PROJECTS", styles['SectionHead']))
        story.append(HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#cccccc"), spaceAfter=4))
        for project in resume_data.get('projects', []):
            entry_parts = [Paragraph(clean_text(project.get('name', '')), styles['JobTitle']), Spacer(1, 2)]
            for desc in clean_list(project.get('description', [])):
                entry_parts.append(Paragraph(clean_text(desc), styles['ResumeBullet'], bulletText="•"))
            entry_parts.append(Spacer(1, 6))
            story.append(KeepTogether(entry_parts))

    # ==== EDUCATION ====
    if resume_data.get('education'):
        education_section = [
            Paragraph("EDUCATION", styles['SectionHead']),
            HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#cccccc"), spaceAfter=4)
        ]
        for edu in resume_data.get('education', []):
            degree_uni = f"<b>{clean_text(edu.get('degree', ''))}</b>, {clean_text(edu.get('university', ''))}"
            education_section.append(create_entry_header(degree_uni, clean_text(edu.get('dates', ''))))
            education_section.append(Spacer(1, 6))
        story.append(KeepTogether(education_section))

    # ==== BUILD DOCUMENT ====
    doc.build(story)
    return buffer.getvalue()
