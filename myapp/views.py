import os
import csv
from io import BytesIO
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import HttpResponse, FileResponse
from django.utils.timezone import localtime
from django.core.files.storage import FileSystemStorage

from .models import Resume, JobRole
from .utils import (
    extract_text_from_pdf,
    extract_text_from_docx,
    extract_entities,
    calculate_matching_score,
    get_required_skills_for_category,
    get_skill_learning_links,
    categorize_resume
)

# ------------------ USER AUTH ------------------
def registerpage(request):
    if request.method == 'POST':
        uname = request.POST.get('uname')
        pword = request.POST.get('pword')
        pword2 = request.POST.get('pword2')
        if pword != pword2:
            return render(request, 'register.html', {'result': 'Passwords do not match!'})
        if User.objects.filter(username=uname).exists():
            return render(request, 'register.html', {'result': 'Username already exists!'})
        User.objects.create_user(username=uname, password=pword)
        return redirect('login')
    return render(request, 'register.html')


def loginpage(request):
    if request.method == 'POST':
        uname = request.POST.get('uname')
        pword = request.POST.get('pword')
        user = authenticate(request, username=uname, password=pword)
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, "Invalid credentials!")
    return render(request, 'login.html')


def logoutpage(request):
    logout(request)
    return redirect('login')


# ------------------ MAIN HOME PAGE ------------------
def homepage(request):
    if not request.user.is_authenticated:
        return redirect('login')

    resumes = Resume.objects.filter(user=request.user).order_by('-uploaded_at')
    score, entities, missing_skills = None, None, []

    if request.method == 'POST':
        job_desc = request.POST.get('job_desc')
        role_name = request.POST.get('category') or 'Custom'
        resume_file = request.FILES.get('resume_file')

        if not resume_file:
            messages.error(request, "Please upload a resume file before analyzing.")
            return redirect("home")

        # Save uploaded file to media/resumes/
        fs = FileSystemStorage(location="media/resumes")
        filename = fs.save(resume_file.name, resume_file)
        file_path = fs.path(filename)

        # Extract text
        text = ""
        if filename.lower().endswith('.pdf'):
            text = extract_text_from_pdf(file_path)
        elif filename.lower().endswith('.docx'):
            text = extract_text_from_docx(file_path)

        # Extract entities
        entities = extract_entities(text, job_desc)

        # Required skills for role
        required_skills = get_required_skills_for_category(role_name)

        # Calculate match score
        score = calculate_matching_score(" ".join(entities.get("Skills", [])),
                                         job_desc or " ".join(required_skills))

        # Find missing skills
        resume_skills = [s.lower() for s in entities.get("Skills", [])]
        missing_skills = [skill for skill in required_skills if skill.lower() not in resume_skills]

        # Detect or use given role
        role_detected = categorize_resume(text) if role_name == 'Custom' else role_name
        job_role, _ = JobRole.objects.get_or_create(name=role_detected)

        # Save Resume record
        Resume.objects.create(
            user=request.user,
            name=entities.get("Name"),
            email=entities.get("Email"),
            phone=entities.get("Phone"),
            skills=", ".join(entities.get("Skills")),
            match_score=score,
            role=job_role,
            uploaded_at=localtime(),
            file=resume_file,
            missing_skills=", ".join(missing_skills)
        )

        messages.success(request, "✅ Resume uploaded and analyzed successfully!")

    return render(request, 'home.html', {
        'resumes': resumes,
        'score': score,
        'entities': entities,
        'missing_skills': missing_skills,
        'job_roles': JobRole.objects.all()
    })


# ------------------ LINKEDIN JOBS HELPERS ------------------
def get_linkedin_jobs_url(role_name):
    """Generate LinkedIn job search URL for a given role name."""
    if not role_name:
        return "https://www.linkedin.com/jobs"
    return f"https://www.linkedin.com/jobs/search/?keywords={role_name.replace(' ', '%20')}"


# ------------------ RECOMMENDATIONS PAGE ------------------
def recommendations_view(request):
    resume_id = request.GET.get("resume_id")
    resume = Resume.objects.filter(id=resume_id, user=request.user).first()

    if not resume:
        return redirect("home")

    # Missing skills + learning links
    missing_skills = [s.strip() for s in (resume.missing_skills or "").split(",") if s.strip()]
    learning_links = get_skill_learning_links(missing_skills)

    # LinkedIn job search link
    linkedin_url = get_linkedin_jobs_url(resume.role.name if resume.role else "")

    return render(request, 'recommendations.html', {
        'resume': resume,
        'missing_skills': missing_skills,
        'learning_links': learning_links,
        'linkedin_url': linkedin_url,
    })


# ------------------ EXPORT CSV ------------------
def export_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="resumes_{request.user.username}.csv"'

    writer = csv.writer(response)
    writer.writerow(["Name", "Email", "Phone", "Skills", "Score", "Role", "Uploaded At"])

    resumes = Resume.objects.filter(user=request.user).order_by("-uploaded_at")
    for r in resumes:
        writer.writerow([
            r.name or "",
            r.email or "",
            r.phone or "",
            r.skills or "",
            f"{r.match_score:.2f}%",
            r.role.name if r.role else "",
            r.uploaded_at.strftime("%Y-%m-%d %H:%M:%S") if r.uploaded_at else ""
        ])

    return response


# ------------------ EXPORT PDF (ALL RESUMES) ------------------
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet

def export_pdf(request):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []

    styles = getSampleStyleSheet()
    title = Paragraph(f"📄 Resume Screening Report - {request.user.username}", styles["Title"])
    elements.append(title)
    elements.append(Spacer(1, 20))

    resumes = Resume.objects.filter(user=request.user).order_by("-uploaded_at")

    if not resumes.exists():
        elements.append(Paragraph("⚠ No resumes found for this user.", styles["Normal"]))
    else:
        for idx, r in enumerate(resumes, start=1):
            elements.append(Paragraph(f"🔹 Resume {idx}", styles["Heading2"]))
            elements.append(Spacer(1, 10))

            elements.append(Paragraph(f"<b>👤 Name:</b> {r.name or '-'}", styles["Normal"]))
            elements.append(Paragraph(f"<b>📧 Email:</b> {r.email or '-'}", styles["Normal"]))
            elements.append(Paragraph(f"<b>📱 Phone:</b> {r.phone or '-'}", styles["Normal"]))
            elements.append(Paragraph(f"<b>🎯 Role:</b> {r.role.name if r.role else '-'}", styles["Normal"]))
            elements.append(Paragraph(f"<b>🧠 Skills:</b> {r.skills or '-'}", styles["Normal"]))
            elements.append(Paragraph(f"<b>🚫 Missing Skills:</b> {r.missing_skills or 'None 🎉'}", styles["Normal"]))
            elements.append(Spacer(1, 20))

    doc.build(elements)
    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f"resumes_{request.user.username}.pdf")


# ------------------ EXPORT SINGLE PDF PER RESUME ------------------
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT

def export_resume_pdf(request, resume_id):
    resume = get_object_or_404(Resume, id=resume_id, user=request.user)
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []

    styles = getSampleStyleSheet()
    normal = ParagraphStyle("Normal", parent=styles["Normal"], fontName="Helvetica", fontSize=11, leading=14, alignment=TA_LEFT)
    heading = ParagraphStyle("Heading", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=16, textColor="darkred")
    title_style = ParagraphStyle("Title", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=16, leading=20, alignment=TA_LEFT, textColor="darkblue")

    # Title
    elements.append(Paragraph("📄 Resume Report", title_style))
    elements.append(Spacer(1, 12))

    # LinkedIn Job Search
    if resume.role:
        linkedin_url = get_linkedin_jobs_url(resume.role.name)
        elements.append(Paragraph("💼 Relevant Jobs:", heading))
        elements.append(Paragraph(f"🔗 <a href='{linkedin_url}'>Search {resume.role.name} Jobs on LinkedIn</a>", normal))
        elements.append(Spacer(1, 10))

    # Extract text for name and key points
    text, extracted_name = "", None
    if resume.file:
        if resume.file.name.lower().endswith(".pdf"):
            text = extract_text_from_pdf(resume.file.path)
        elif resume.file.name.lower().endswith(".docx"):
            text = extract_text_from_docx(resume.file.path)
        entities = extract_entities(text)
        extracted_name = entities.get("Name")

    # Basic Info
    elements.append(Paragraph("👤 Basic Information", heading))
    elements.append(Paragraph(f"📝 <b>Name:</b> {extracted_name or resume.name or 'Not Provided'}", normal))
    elements.append(Paragraph(f"📧 <b>Email:</b> {resume.email or 'Not Provided'}", normal))
    elements.append(Paragraph(f"📱 <b>Phone:</b> {resume.phone or 'Not Provided'}", normal))
    elements.append(Paragraph(f"🎯 <b>Role Applied:</b> {resume.role.name if resume.role else 'N/A'}", normal))
    elements.append(Paragraph(f"📊 <b>Match Score:</b> {resume.match_score:.2f}%", normal))
    elements.append(Spacer(1, 12))

    # Skills
    elements.append(Paragraph("🛠 Skills Overview", heading))
    elements.append(Paragraph(f"✅ <b>Skills:</b> {resume.skills or 'Not Found'}", normal))
    elements.append(Paragraph(f"❌ <b>Missing Skills:</b> {resume.missing_skills or 'None 🎉'}", normal))
    elements.append(Spacer(1, 12))

    # Recommendations
    missing = [s.strip() for s in (resume.missing_skills or "").split(",") if s.strip()]
    elements.append(Paragraph("📚 Learning Recommendations", heading))
    if missing:
        links = get_skill_learning_links(missing)
        for skill, skill_links in links.items():
            elements.append(Paragraph(f"⚡ {skill.title()}:", normal))
            for label, url in skill_links:
                elements.append(Paragraph(f"🔗 {label} → {url}", normal))
            elements.append(Spacer(1, 4))
    else:
        elements.append(Paragraph("🎉 No recommendations needed!", normal))

    # Key Points
    if text:
        elements.append(Spacer(1, 12))
        elements.append(Paragraph("📌 Key Points in Resume", heading))
        for key, val in entities.items():
            if key in ["Name", "Email", "Phone"]:
                continue
            elements.append(Paragraph(f"✔ <b>{key}:</b> {', '.join(val) if isinstance(val, list) else val}", normal))

    doc.build(elements)
    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f"resume_{resume.id}.pdf")
