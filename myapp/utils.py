import re
import spacy
import pdfplumber
import docx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Load SpaCy English model
nlp = spacy.load("en_core_web_sm")

# -------- 1) Text extractors --------
def extract_text_from_pdf(pdf_file) -> str:
    with pdfplumber.open(pdf_file) as pdf:
        return " ".join(page.extract_text() or "" for page in pdf.pages)

def extract_text_from_docx(docx_file) -> str:
    document = docx.Document(docx_file)
    return " ".join(para.text for para in document.paragraphs)

# -------- 2) Skills helper --------
def extract_skills_from_text(text: str) -> list:
    skill_keywords = [
        "python", "java", "sql", "excel", "power bi", "tableau",
        "machine learning", "deep learning", "nlp", "django", "flask",
        "html", "css", "javascript", "c++", "r", "pandas", "numpy",
        "matplotlib", "seaborn", "photoshop", "illustrator", "figma"
    ]
    found = []
    lower = text.lower()
    for s in skill_keywords:
        if s in lower:
            found.append(s)
    return list(dict.fromkeys(found))

# -------- 3) Matching score --------
def calculate_matching_score(resume_text: str, job_desc: str) -> float:
    if not resume_text.strip() or not job_desc.strip():
        return 0.0
    vectorizer = TfidfVectorizer()
    vectors = vectorizer.fit_transform([resume_text, job_desc])
    tfidf_score = cosine_similarity(vectors[0:1], vectors[1:2])[0][0]

    resume_skills = set(extract_skills_from_text(resume_text))
    jd_skills = set(extract_skills_from_text(job_desc))
    skill_score = len(resume_skills & jd_skills) / max(len(jd_skills), 1)

    final_score = (0.7 * tfidf_score + 0.3 * skill_score) * 100
    return round(final_score, 2)

# -------- 4) Entity extraction --------
def extract_entities(text: str, job_desc: str = "") -> dict:
    emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', text)
    email = emails[0] if emails else "Not Found"
    phones = re.findall(r'\+?\d[\d\s\-()]{8,15}\d', text)
    phone = phones[0] if phones else "Not Found"
    resume_skills = extract_skills_from_text(text)
    return {"Name": "Candidate", "Email": email, "Phone": phone, "Skills": resume_skills or ["Not Found"]}

# -------- 5) Role → required skills --------
def get_required_skills_for_category(category):
    skill_map = {
        'Teacher': ['communication', 'classroom management', 'lesson planning', 'subject knowledge'],
        'News Reporter': ['journalism', 'writing', 'research', 'public speaking', 'editing'],
        'Worker': ['safety', 'teamwork', 'time management'],
        'Lawyer': ['legal research', 'drafting', 'communication', 'courtroom skills'],
        'Designer': ['creativity', 'photoshop', 'illustrator', 'ui/ux', 'figma'],
        'Doctor': ['diagnosis', 'surgery', 'medical knowledge', 'patient care'],
        'Engineer': ['problem solving', 'mathematics', 'design', 'project management'],
        'Software Engineer': ['python', 'java', 'c++', 'html', 'css', 'javascript', 'django', 'flask'],
        'Data Analyst': ['python', 'sql', 'excel', 'tableau', 'power bi', 'statistics', 'matplotlib', 'seaborn'],
        'HR Manager': ['recruitment', 'payroll', 'onboarding', 'employee engagement'],
        'Marketing Specialist': ['seo', 'social media', 'email marketing', 'google ads'],
    }
    return skill_map.get(category, [])

# -------- 6) Learning links --------
def get_skill_learning_links(missing_skills):
    base = {
        "communication": [("📘 Coursera: Communication Skills", "https://www.coursera.org/learn/wharton-communication")],
        "classroom management": [("📘 Edutopia: Classroom Management", "https://www.edutopia.org/classroom-management")],
        "lesson planning": [("📘 Coursera: Lesson Planning", "https://www.coursera.org/learn/lesson-planning")],
        "subject knowledge": [("🎓 Khan Academy", "https://www.khanacademy.org/")],
        "journalism": [("📰 Coursera: Journalism", "https://www.coursera.org/specializations/journalism")],
        "writing": [("✍️ Coursera: Writing Specialization", "https://www.coursera.org/specializations/creative-writing")],
        "research": [("🔍 Udemy: Research Skills", "https://www.udemy.com/course/research-methods/")],
        "public speaking": [("🎤 Coursera: Public Speaking", "https://www.coursera.org/learn/public-speaking")],
        "editing": [("📝 Udemy: Editing Masterclass", "https://www.udemy.com/course/editing-masterclass/")],
        "safety": [("⚠️ OSHA Training", "https://www.osha.gov/training")],
        "teamwork": [("👥 Coursera: Teamwork", "https://www.coursera.org/learn/teamwork-skills")],
        "time management": [("⏳ Coursera: Time Management", "https://www.coursera.org/learn/work-smarter-not-harder")],
        "legal research": [("⚖️ Harvard Legal Research", "https://guides.library.harvard.edu/research")],
        "drafting": [("📘 Legal Drafting", "https://www.advocatespedia.com/legal-drafting")],
        "courtroom skills": [("⚖️ Trial Advocacy", "https://trialguides.com/")],
        "creativity": [("💡 Coursera: Creative Thinking", "https://www.coursera.org/learn/creative-thinking")],
        "photoshop": [("🎨 Adobe Photoshop Learn", "https://helpx.adobe.com/photoshop/tutorials.html")],
        "illustrator": [("🎨 Adobe Illustrator Learn", "https://helpx.adobe.com/illustrator/tutorials.html")],
        "ui/ux": [("🎨 Coursera: UI/UX Design", "https://www.coursera.org/specializations/ui-ux-design")],
        "figma": [("🎨 Figma Learn", "https://help.figma.com/")],
        "diagnosis": [("⚕️ Coursera: Clinical Diagnosis", "https://www.coursera.org/learn/clinical-diagnosis")],
        "surgery": [("⚕️ Johns Hopkins Surgery Training", "https://www.hopkinsmedicine.org/surgery/education-training/")],
        "medical knowledge": [("⚕️ PubMed Resources", "https://pubmed.ncbi.nlm.nih.gov/")],
        "patient care": [("🏥 WHO: Patient Safety", "https://www.who.int/teams/integrated-health-services/patient-safety")],
        "problem solving": [("🧩 Coursera: Problem Solving", "https://www.coursera.org/learn/problem-solving")],
        "mathematics": [("📘 Khan Academy: Math", "https://www.khanacademy.org/math")],
        "design": [("🎨 Coursera: Design Thinking", "https://www.coursera.org/learn/uva-darden-design-thinking-innovation")],
        "project management": [("📊 PMI Project Management", "https://www.pmi.org/learning/training-development")],
        "python": [("🐍 Python FreeCodeCamp", "https://www.youtube.com/watch?v=rfscVS0vtbw")],
        "java": [("☕ Java Programming", "https://www.w3schools.com/java/")],
        "c++": [("💻 Learn C++", "https://www.learncpp.com/")],
        "html": [("🌐 W3Schools HTML", "https://www.w3schools.com/html/")],
        "css": [("🎨 W3Schools CSS", "https://www.w3schools.com/css/")],
        "javascript": [("⚡ W3Schools JavaScript", "https://www.w3schools.com/js/")],
        "django": [("🌐 Django Docs", "https://docs.djangoproject.com/en/stable/")],
        "flask": [("🌐 Flask Docs", "https://flask.palletsprojects.com/en/stable/")],
        "sql": [("🗄️ SQL W3Schools", "https://www.w3schools.com/sql/")],
        "excel": [("📊 Excel Basics", "https://www.excel-easy.com/")],
        "tableau": [("📈 Tableau Free Training", "https://www.tableau.com/learn/training")],
        "power bi": [("📊 Microsoft Power BI Learn", "https://learn.microsoft.com/en-us/power-bi/")],
        "statistics": [("📘 Khan Academy: Statistics", "https://www.khanacademy.org/math/statistics-probability")],
        "matplotlib": [("📈 Matplotlib Docs", "https://matplotlib.org/stable/tutorials/")],
        "seaborn": [("📊 Seaborn Docs", "https://seaborn.pydata.org/tutorial.html")],
        "recruitment": [("👥 Recruitment Guide", "https://www.hiring.monster.com/recruitment-guide/")],
        "payroll": [("💰 Payroll Basics", "https://www.investopedia.com/terms/p/payroll.asp")],
        "onboarding": [("📘 Onboarding Guide", "https://www.shrm.org/resourcesandtools/hr-topics/talent-acquisition/pages/onboarding.aspx")],
        "employee engagement": [("👥 Employee Engagement", "https://www.gallup.com/topic/category_employee_engagement.aspx")],
        "seo": [("🔍 SEO Guide", "https://moz.com/beginners-guide-to-seo")],
        "social media": [("📱 Social Media Marketing", "https://www.coursera.org/specializations/social-media-marketing")],
        "email marketing": [("📧 Email Marketing", "https://mailchimp.com/email-marketing/")],
        "google ads": [("📊 Google Ads Training", "https://skillshop.experience.google/")],
    }

    result = {}
    for s in missing_skills:
        key = s.strip().lower()
        if key in base:
            result[s] = base[key]
        else:
            result[s] = [("🔍 Google it", f"https://www.google.com/search?q=learn+{s}")]
    return result

# -------- 7) Auto categorizer --------
def categorize_resume(text):
    categories = {
        'Data Analyst': ['data', 'analysis', 'statistics', 'power bi', 'excel', 'tableau', 'insights'],
        'Software Engineer': ['java', 'python', 'django', 'flask', 'developer', 'react', 'c++', 'javascript'],
        'HR Manager': ['hiring', 'payroll', 'recruitment', 'employee engagement', 'onboarding'],
        'Marketing Specialist': ['seo', 'campaign', 'ads', 'marketing', 'social media'],
        'Doctor': ['hospital', 'patient', 'surgery', 'diagnosis'],
        'Teacher': ['classroom', 'lesson', 'students', 'curriculum'],
    }
    text_l = text.lower()
    for cat, keywords in categories.items():
        if any(k in text_l for k in keywords):
            return cat
    return "Custom"
























"""def get_skill_learning_links(missing_skills):

    base = {
        # --- Teacher ---
        'communication': [
            ("📘 Coursera: Communication Skills", "https://www.coursera.org/learn/wharton-communication"),
            ("🎓 EdX: Workplace Communication", "https://www.edx.org/course/workplace-communication")
        ],
        'classroom management': [
            ("📘 Edutopia: Classroom Management", "https://www.edutopia.org/classroom-management"),
            ("🎓 Coursera: Teaching Strategies", "https://www.coursera.org/specializations/teaching-strategies")
        ],
        'lesson planning': [
            ("📘 Lesson Plan Resources", "https://www.teachervision.com/lesson-planning"),
            ("🎓 Coursera: Lesson Planning", "https://www.coursera.org/learn/lesson-planning")
        ],
        'subject knowledge': [
            ("🎓 Khan Academy", "https://www.khanacademy.org/"),
            ("📘 OpenLearn Subject Guides", "https://www.open.edu/openlearn/")
        ],

        # --- News Reporter ---
        'journalism': [
            ("📰 Coursera: Journalism Skills", "https://www.coursera.org/specializations/journalism"),
            ("📘 GFG: Journalism Basics", "https://www.geeksforgeeks.org/journalism/")
        ],
        'writing': [
            ("✍️ Coursera: Writing Specialization", "https://www.coursera.org/specializations/creative-writing"),
            ("📘 Grammarly: Writing Tips", "https://www.grammarly.com/blog/")
        ],
        'research': [
            ("🔍 Udemy: Research Skills", "https://www.udemy.com/course/research-methods/"),
            ("📘 MIT: Research Resources", "https://libraries.mit.edu/research-support/")
        ],
        'public speaking': [
            ("🎤 Coursera: Public Speaking", "https://www.coursera.org/learn/public-speaking"),
            ("📘 Toastmasters: Tips", "https://www.toastmasters.org/resources/public-speaking-tips")
        ],
        'editing': [
            ("📝 Udemy: Editing Masterclass", "https://www.udemy.com/course/editing-masterclass/"),
            ("📘 Editing Basics", "https://www.theeditorsblog.net/")
        ],

        # --- Worker ---
        'safety': [
            ("⚠️ OSHA Safety Training", "https://www.osha.gov/training"),
            ("📘 Safety Culture", "https://safetyculture.com/topics/")
        ],
        'teamwork': [
            ("👥 Coursera: Teamwork Skills", "https://www.coursera.org/learn/teamwork-skills"),
            ("📘 MindTools: Teamwork", "https://www.mindtools.com/au3j7v4/teamwork-skills")
        ],
        'time management': [
            ("⏳ Coursera: Time Management", "https://www.coursera.org/learn/work-smarter-not-harder"),
            ("📘 MindTools: Time Management", "https://www.mindtools.com/pages/main/newMN_HTE.htm")
        ],

        # --- Lawyer ---
        'legal research': [
            ("⚖️ Harvard: Legal Research", "https://guides.library.harvard.edu/research"),
            ("📘 Basics of Law", "https://www.geeksforgeeks.org/law/")
        ],
        'drafting': [
            ("📘 Legal Drafting Skills", "https://www.advocatespedia.com/legal-drafting"),
            ("🎓 Coursera: Contract Drafting", "https://www.coursera.org/learn/contract-law")
        ],
        'courtroom skills': [
            ("⚖️ Advocacy Training Council", "https://www.advocacytrainingcouncil.org/"),
            ("📘 Trial Advocacy", "https://trialguides.com/")
        ],

        # --- Designer ---
        'creativity': [
            ("💡 IDEO U Creativity", "https://www.ideou.com/pages/creativity"),
            ("🎓 Coursera: Creative Thinking", "https://www.coursera.org/learn/creative-thinking")
        ],
        'photoshop': [
            ("🎨 Adobe Photoshop Learn", "https://helpx.adobe.com/photoshop/tutorials.html"),
            ("📘 FreeCodeCamp Photoshop", "https://www.freecodecamp.org/news/tag/photoshop/")
        ],
        'illustrator': [
            ("🎨 Adobe Illustrator Learn", "https://helpx.adobe.com/illustrator/tutorials.html"),
            ("📘 GFG Illustrator Guide", "https://www.geeksforgeeks.org/adobe-illustrator/")
        ],
        'ui/ux': [
            ("🎨 Coursera: UI/UX Design", "https://www.coursera.org/specializations/ui-ux-design"),
            ("📘 Interaction Design Foundation", "https://www.interaction-design.org/")
        ],
        'figma': [
            ("🎨 Figma Learn", "https://help.figma.com/hc/en-us/categories/360002043614-Learn-Design"),
            ("📘 FreeCodeCamp Figma", "https://www.freecodecamp.org/news/tag/figma/")
        ],

        # --- Doctor ---
        'diagnosis': [
            ("⚕️ Coursera: Clinical Diagnosis", "https://www.coursera.org/learn/clinical-diagnosis"),
            ("📘 Medscape: Diagnosis Resources", "https://emedicine.medscape.com/")
        ],
        'surgery': [
            ("⚕️ Johns Hopkins Surgery Training", "https://www.hopkinsmedicine.org/surgery/education-training/"),
            ("📘 WebSurg Online Surgery", "https://www.websurg.com/")
        ],
        'medical knowledge': [
            ("⚕️ PubMed Resources", "https://pubmed.ncbi.nlm.nih.gov/"),
            ("🎓 Coursera: Medical Neuroscience", "https://www.coursera.org/learn/medical-neuroscience")
        ],
        'patient care': [
            ("🏥 WHO: Patient Safety", "https://www.who.int/teams/integrated-health-services/patient-safety"),
            ("🎓 Coursera: Patient Care", "https://www.coursera.org/learn/patient-care")
        ],

        # --- Engineer ---
        'problem solving': [
            ("🧩 Coursera: Problem Solving", "https://www.coursera.org/learn/problem-solving"),
            ("📘 MindTools: Problem Solving", "https://www.mindtools.com/pages/main/newMN_TMC.htm")
        ],
        'mathematics': [
            ("📘 Khan Academy: Math", "https://www.khanacademy.org/math"),
            ("🎓 Coursera: Applied Mathematics", "https://www.coursera.org/browse/math-and-logic")
        ],
        'design': [
            ("🎨 Coursera: Design Thinking", "https://www.coursera.org/learn/uva-darden-design-thinking-innovation"),
            ("📘 IDEO: Design Thinking", "https://www.ideou.com/pages/design-thinking")
        ],
        'project management': [
            ("📊 PMI Project Management", "https://www.pmi.org/learning/training-development"),
            ("🎓 Coursera: Google Project Management", "https://www.coursera.org/professional-certificates/google-project-management")
        ],

        # --- Software Engineer ---
        'python': [
            ("🐍 Python Docs", "https://docs.python.org/3/"),
            ("📘 FreeCodeCamp Python", "https://www.freecodecamp.org/learn/python/")
        ],
        'java': [
            ("☕ Java Programming", "https://www.learnjavaonline.org/"),
            ("📘 Oracle Java Tutorials", "https://docs.oracle.com/javase/tutorial/")
        ],
        'c++': [
            ("💻 C++ Tutorial", "https://www.learncpp.com/"),
            ("📘 GeeksforGeeks C++", "https://www.geeksforgeeks.org/c-plus-plus/")
        ],
        'html': [
            ("🌐 W3Schools HTML", "https://www.w3schools.com/html/"),
            ("📘 MDN HTML Guide", "https://developer.mozilla.org/en-US/docs/Web/HTML")
        ],
        'css': [
            ("🎨 W3Schools CSS", "https://www.w3schools.com/css/"),
            ("📘 MDN CSS Guide", "https://developer.mozilla.org/en-US/docs/Web/CSS")
        ],
        'javascript': [
            ("⚡ W3Schools JS", "https://www.w3schools.com/js/"),
            ("📘 MDN JavaScript", "https://developer.mozilla.org/en-US/docs/Web/JavaScript")
        ],
        'django': [
            ("🌐 Django Docs", "https://docs.djangoproject.com/en/stable/"),
            ("📘 Django Tutorial", "https://www.geeksforgeeks.org/django-tutorial/")
        ],
        'flask': [
            ("🌐 Flask Docs", "https://flask.palletsprojects.com/"),
            ("📘 Flask Mega-Tutorial", "https://blog.miguelgrinberg.com/post/the-flask-mega-tutorial-part-i-hello-world")
        ],

        # --- Data Analyst ---
        'sql': [
            ("🗄 SQLBolt", "https://sqlbolt.com/"),
            ("📘 W3Schools SQL", "https://www.w3schools.com/sql/")
        ],
        'excel': [
            ("📊 Excel Easy", "https://www.excel-easy.com/"),
            ("📘 Microsoft Excel Training", "https://support.microsoft.com/excel")
        ],
        'tableau': [
            ("📊 Tableau Learning", "https://www.tableau.com/learn/training"),
            ("📘 Free Tableau Resources", "https://www.datacamp.com/courses/introduction-to-tableau")
        ],
        'power bi': [
            ("📊 Microsoft Power BI Docs", "https://learn.microsoft.com/power-bi/"),
            ("📘 Edureka Power BI", "https://www.edureka.co/power-bi-training")
        ],
        'statistics': [
            ("📊 Khan Academy Statistics", "https://www.khanacademy.org/math/statistics-probability"),
            ("🎓 Coursera: Statistics with Python", "https://www.coursera.org/specializations/statistics-with-python")
        ],
        'matplotlib': [
            ("📊 Matplotlib Docs", "https://matplotlib.org/stable/users/index.html"),
            ("📘 Matplotlib Tutorial", "https://www.w3schools.com/python/matplotlib_intro.asp")
        ],
        'seaborn': [
            ("📊 Seaborn Docs", "https://seaborn.pydata.org/"),
            ("📘 Seaborn Tutorial", "https://www.geeksforgeeks.org/seaborn-tutorial/")
        ],

        # --- HR Manager ---
        'recruitment': [
            ("👥 LinkedIn Learning: Recruitment", "https://www.linkedin.com/learning/topics/recruiting"),
            ("📘 HR Toolkit Recruitment", "https://resources.workable.com/tutorial/recruitment")
        ],
        'payroll': [
            ("💰 Payroll Basics", "https://www.investopedia.com/terms/p/payroll.asp"),
            ("📘 HR Payroll Training", "https://www.hrpayrollsystems.net/")
        ],
        'onboarding': [
            ("🚀 SHRM Onboarding", "https://www.shrm.org/resourcesandtools/hr-topics/talent-acquisition/pages/onboarding.aspx"),
            ("📘 BambooHR Onboarding Guide", "https://www.bamboohr.com/hr-glossary/onboarding/")
        ],
        'employee engagement': [
            ("👥 Gallup Engagement", "https://www.gallup.com/topic/employee_engagement.aspx"),
            ("📘 Forbes Engagement Strategies", "https://www.forbes.com/sites/forbeshumanresourcescouncil/collections/employee-engagement/")
        ],

        # --- Marketing Specialist ---
        'seo': [
            ("🔍 Moz SEO Guide", "https://moz.com/beginners-guide-to-seo"),
            ("📘 Neil Patel SEO", "https://neilpatel.com/what-is-seo/")
        ],
        'social media': [
            ("📱 Social Media Examiner", "https://www.socialmediaexaminer.com/"),
            ("📘 HubSpot Social Media", "https://blog.hubspot.com/marketing/social-media-marketing")
        ],
        'email marketing': [
            ("📧 Mailchimp Email Marketing", "https://mailchimp.com/email-marketing/"),
            ("📘 HubSpot Email Marketing", "https://blog.hubspot.com/marketing/email-marketing")
        ],
        'google ads': [
            ("📢 Google Ads Help", "https://support.google.com/google-ads/"),
            ("📘 WordStream Google Ads Guide", "https://www.wordstream.com/google-ads")
        ],
    }

    result = {}
    for s in missing_skills:
        key = s.strip().lower()
        if key in base:
            result[s] = base[key]
        else:
            result[s] = [("🔍 Google it", f"https://www.google.com/search?q=learn+{s}")]
    return result"""
