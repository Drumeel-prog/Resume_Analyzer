import os
from datetime import timedelta
from pathlib import Path
from dotenv import dotenv_values

# Absolute path so config works no matter which directory the app is started from
ENV_FILE = Path(__file__).resolve().parent / ".env"

# Base configuration
class Config:
    """Base configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or dotenv_values(ENV_FILE).get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///resume_analyzer.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Upload configuration
    UPLOAD_FOLDER = 'app/uploads'
    DATABASE_FOLDER = 'app/database'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc'}

    # Storage backend - see app/storage.py for the abstraction layer.
    # 'local' today; set to a future value ('s3', 'cloudinary', 'azure', ...)
    # once that backend is implemented and registered in get_storage().
    STORAGE_BACKEND = os.environ.get('STORAGE_BACKEND', 'local')
    
    # Session configuration
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    # "Remember Me" cookie configuration (Flask-Login) - mirrors session
    # cookie hardening above so a remembered login is just as protected.
    REMEMBER_COOKIE_DURATION = timedelta(days=14)
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = 'Lax'
    REMEMBER_COOKIE_SECURE = False  # Set to True in production with HTTPS
    
    # Skills database - covers every profession (tech, healthcare, business,
    # creative, trades, ...). Category keys are also used by JOB_ROLES and
    # PROFESSION_FIELDS, so keep them stable.
    SKILLS_DATABASE = {
        # --- Information Technology ---
        'python': ['python', 'django', 'flask', 'fastapi', 'pandas', 'numpy', 'scipy'],
        'javascript': ['javascript', 'js', 'nodejs', 'node.js', 'typescript', 'react', 'vue', 'angular'],
        'java': ['java', 'spring', 'spring boot', 'maven', 'junit'],
        'html': ['html', 'html5', 'semantic html'],
        'css': ['css', 'css3', 'sass', 'scss', 'bootstrap', 'tailwind', 'materialize'],
        'sql': ['sql', 'mysql', 'postgresql', 'oracle', 'sqlite', 'mssql', 'tsql', 'mongodb', 'nosql'],
        'machine learning': ['machine learning', 'ml', 'tensorflow', 'keras', 'scikit-learn', 'pytorch', 'sklearn', 'nlp', 'deep learning'],
        'data analysis': ['data analysis', 'data analytics', 'tableau', 'power bi', 'excel', 'microsoft excel', 'r language', 'statistical analysis', 'spss', 'sas'],
        'cloud': ['aws', 'azure', 'gcp', 'google cloud', 'docker', 'kubernetes', 'devops', 'ci/cd'],
        'git': ['git', 'github', 'gitlab', 'bitbucket', 'version control'],
        'api': ['rest api', 'restful', 'http', 'json', 'api design', 'graphql'],
        'testing': ['testing', 'pytest', 'junit', 'unittest', 'mocha', 'jest', 'cypress', 'selenium'],
        # --- Healthcare & Medicine ---
        'healthcare & medical': ['patient care', 'clinical', 'diagnosis', 'treatment plan', 'medical records', 'healthcare', 'hospital', 'surgery', 'emergency care', 'vital signs', 'epidemiology', 'hipaa', 'medical coding', 'charting', 'ward', 'outpatient', 'inpatient'],
        'nursing': ['nursing', 'registered nurse', 'bedside care', 'medication administration', 'patient assessment', 'care plan', 'triage', 'icu', 'bcls', 'acls'],
        'pharmacy': ['pharmacy', 'pharmacist', 'dispensing', 'drug interaction', 'prescription', 'medication therapy', 'formulary', 'pharmacovigilance'],
        # --- Management & Business ---
        'management': ['management', 'manager', 'leadership', 'operations', 'strategic planning', 'stakeholder', 'performance review', 'budget', 'team lead', 'supervision', 'kpi', 'okr', 'resource allocation', 'decision making'],
        'finance & accounting': ['accounting', 'financial reporting', 'budgeting', 'forecasting', 'audit', 'tax', 'gaap', 'invoice', 'ledger', 'reconciliation', 'financial analysis', 'accounts payable', 'accounts receivable', 'cost control', 'cpa'],
        'marketing': ['marketing', 'seo', 'sem', 'social media marketing', 'brand', 'campaign', 'market research', 'google analytics', 'email marketing', 'advertising', 'content marketing', 'lead generation'],
        'sales': ['sales', 'salesforce', 'crm', 'quota', 'cold calling', 'negotiation', 'account management', 'b2b', 'pipeline', 'prospecting', 'client acquisition', 'upselling'],
        'human resources': ['human resources', 'recruitment', 'hiring', 'onboarding', 'employee relations', 'payroll', 'hris', 'talent acquisition', 'training and development', 'performance management', 'diversity and inclusion'],
        # --- Education, Legal, Creative ---
        'education & teaching': ['teaching', 'curriculum', 'lesson plan', 'classroom management', 'instruction', 'grading', 'syllabus', 'tutoring', 'pedagogy', 'student assessment', 'e-learning'],
        'legal': ['legal research', 'litigation', 'compliance', 'contract review', 'paralegal', 'case law', 'regulatory', 'attorney', 'legal writing', 'due diligence', 'intellectual property'],
        'creative design': ['graphic design', 'illustration', 'photoshop', 'illustrator', 'figma', 'sketch', 'typography', 'branding', 'visual design', 'adobe', 'animation', 'storyboard', 'color theory', 'layout design'],
        'writing & content': ['content writing', 'copywriting', 'editing', 'proofreading', 'technical writing', 'blogging', 'journalism', 'editorial', 'publishing', 'seo writing', 'ghostwriting'],
        'media & communications': ['public relations', 'media relations', 'press release', 'broadcast', 'video editing', 'photography', 'podcast', 'communications strategy', 'crisis communication', 'event coordination'],
        # --- Engineering, Science, Skilled Trades ---
        'engineering & manufacturing': ['autocad', 'solidworks', 'matlab', 'mechanical design', 'electrical circuits', 'civil engineering', 'structural analysis', 'surveying', 'gis', 'plc', 'hvac', 'manufacturing', 'lean six sigma', 'quality control', 'production line'],
        'science & research': ['laboratory', 'experiment', 'clinical trial', 'scientific writing', 'grant writing', 'assay', 'chromatography', 'microscopy', 'genomics', 'lab safety', 'hypothesis', 'irb'],
        'construction & trades': ['construction', 'blueprint', 'welding', 'carpentry', 'plumbing', 'electrical wiring', 'masonry', 'osha', 'site safety', 'building codes', 'heavy equipment', 'millwork'],
        # --- Service, Admin, Retail ---
        'hospitality & tourism': ['hospitality', 'hotel', 'restaurant', 'food and beverage', 'guest services', 'front desk', 'catering', 'housekeeping', 'reservation', 'tourism', 'culinary', 'menu planning'],
        'retail & customer service': ['retail', 'customer service', 'point of sale', 'merchandising', 'inventory', 'cash handling', 'client relations', 'customer satisfaction', 'complaint resolution', 'product knowledge'],
        'logistics & supply chain': ['logistics', 'supply chain', 'warehouse', 'procurement', 'shipping', 'freight', 'demand planning', 'distribution', 'erp', 'sku', 'inventory management'],
        'administrative support': ['administrative', 'scheduling', 'data entry', 'microsoft office', 'ms office', 'microsoft word', 'microsoft powerpoint', 'filing', 'correspondence', 'office management', 'calendar management', 'travel arrangements'],
        'beauty & wellness': ['skincare', 'makeup', 'hair styling', 'salon', 'manicure', 'pedicure', 'waxing', 'facial', 'beauty treatment', 'cosmetics', 'hair coloring', 'barbering', 'massage therapy', 'spa', 'lash extensions', 'nail art'],
        'real estate': ['real estate', 'property management', 'mls', 'leasing', 'tenant', 'commercial property', 'residential sales', 'closing', 'home inspection', 'realtor'],
        # --- Universal professional skills (every profession) ---
        'soft skills': ['communication', 'teamwork', 'problem solving', 'critical thinking', 'time management', 'adaptability', 'attention to detail', 'interpersonal skills', 'collaboration', 'organization', 'leadership skills', 'work ethic'],
    }

    # Job roles mapping based on skill categories (keys of SKILLS_DATABASE).
    # 'field' links each role to a PROFESSION_FIELDS entry for profession-aware
    # matching.
    JOB_ROLES = {
        # --- Information Technology ---
        'backend_developer': {'skills': ['python', 'java', 'sql', 'api'], 'description': 'Backend Developer', 'field': 'Information Technology'},
        'frontend_developer': {'skills': ['javascript', 'html', 'css'], 'description': 'Frontend Developer', 'field': 'Information Technology'},
        'full_stack_developer': {'skills': ['python', 'javascript', 'sql', 'html', 'css'], 'description': 'Full Stack Developer', 'field': 'Information Technology'},
        'data_scientist': {'skills': ['python', 'machine learning', 'data analysis', 'sql'], 'description': 'Data Scientist', 'field': 'Information Technology'},
        'ml_engineer': {'skills': ['python', 'machine learning', 'cloud', 'testing'], 'description': 'ML Engineer', 'field': 'Information Technology'},
        'devops_engineer': {'skills': ['cloud', 'git', 'docker', 'python', 'testing'], 'description': 'DevOps Engineer', 'field': 'Information Technology'},
        'qa_engineer': {'skills': ['testing', 'api', 'sql', 'git'], 'description': 'QA Engineer', 'field': 'Information Technology'},
        # --- Healthcare ---
        'physician': {'skills': ['healthcare & medical'], 'description': 'Doctor / Physician', 'field': 'Healthcare & Medicine'},
        'nurse': {'skills': ['nursing', 'healthcare & medical'], 'description': 'Registered Nurse', 'field': 'Healthcare & Medicine'},
        'pharmacist': {'skills': ['pharmacy', 'healthcare & medical'], 'description': 'Pharmacist', 'field': 'Healthcare & Medicine'},
        'healthcare_admin': {'skills': ['healthcare & medical', 'management'], 'description': 'Healthcare Administrator', 'field': 'Healthcare & Medicine'},
        # --- Management & Business ---
        'general_manager': {'skills': ['management'], 'description': 'General / Operations Manager', 'field': 'Management'},
        'project_manager': {'skills': ['management', 'soft skills'], 'description': 'Project Manager', 'field': 'Management'},
        'hr_manager': {'skills': ['human resources', 'management'], 'description': 'HR Manager', 'field': 'Management'},
        'accountant': {'skills': ['finance & accounting'], 'description': 'Accountant', 'field': 'Finance & Accounting'},
        'financial_analyst': {'skills': ['finance & accounting', 'data analysis'], 'description': 'Financial Analyst', 'field': 'Finance & Accounting'},
        'marketing_manager': {'skills': ['marketing'], 'description': 'Marketing Manager', 'field': 'Marketing & Sales'},
        'sales_executive': {'skills': ['sales'], 'description': 'Sales Executive', 'field': 'Marketing & Sales'},
        'digital_marketer': {'skills': ['marketing', 'data analysis'], 'description': 'Digital Marketer', 'field': 'Marketing & Sales'},
        # --- Education, Legal, Creative ---
        'teacher': {'skills': ['education & teaching'], 'description': 'Teacher / Educator', 'field': 'Education & Teaching'},
        'lawyer': {'skills': ['legal'], 'description': 'Lawyer / Legal Counsel', 'field': 'Legal'},
        'graphic_designer': {'skills': ['creative design'], 'description': 'Graphic Designer', 'field': 'Arts & Creative'},
        'content_writer': {'skills': ['writing & content'], 'description': 'Content Writer / Editor', 'field': 'Arts & Creative'},
        'journalist': {'skills': ['writing & content', 'media & communications'], 'description': 'Journalist / PR Specialist', 'field': 'Arts & Creative'},
        # --- Engineering, Science, Trades ---
        'engineer': {'skills': ['engineering & manufacturing'], 'description': 'Engineer (Civil/Mechanical/Electrical)', 'field': 'Engineering & Manufacturing'},
        'scientist': {'skills': ['science & research'], 'description': 'Research Scientist', 'field': 'Science & Research'},
        'lab_technician': {'skills': ['science & research', 'healthcare & medical'], 'description': 'Laboratory Technician', 'field': 'Science & Research'},
        'skilled_trades': {'skills': ['construction & trades'], 'description': 'Skilled Trades Professional', 'field': 'Construction & Trades'},
        # --- Service, Admin, Retail ---
        'hotel_manager': {'skills': ['hospitality & tourism', 'management'], 'description': 'Hospitality / Hotel Manager', 'field': 'Hospitality & Tourism'},
        'customer_service_rep': {'skills': ['retail & customer service'], 'description': 'Customer Service Specialist', 'field': 'Retail & Customer Service'},
        'retail_manager': {'skills': ['retail & customer service', 'management'], 'description': 'Retail Store Manager', 'field': 'Retail & Customer Service'},
        'logistics_coordinator': {'skills': ['logistics & supply chain'], 'description': 'Logistics Coordinator', 'field': 'Logistics & Supply Chain'},
        'office_administrator': {'skills': ['administrative support'], 'description': 'Office Administrator', 'field': 'Office Administration'},
        'executive_assistant': {'skills': ['administrative support', 'management'], 'description': 'Executive Assistant', 'field': 'Office Administration'},
        'beautician': {'skills': ['beauty & wellness'], 'description': 'Beautician / Salon Professional', 'field': 'Beauty & Wellness'},
        'makeup_artist': {'skills': ['beauty & wellness', 'creative design'], 'description': 'Makeup Artist', 'field': 'Beauty & Wellness'},
        'real_estate_agent': {'skills': ['real estate', 'sales'], 'description': 'Real Estate Agent', 'field': 'Real Estate'},
    }

    # Profession fields used to detect which profession a resume belongs to.
    # categories: SKILLS_DATABASE keys detected in the resume (weight 3 each).
    # keywords: job-title / industry words; hits near the top of the resume
    # (first 400 chars) count 3, hits elsewhere count 1.
    PROFESSION_FIELDS = {
        'Information Technology': {
            'categories': ['python', 'javascript', 'java', 'html', 'css', 'sql', 'machine learning', 'data analysis', 'cloud', 'git', 'api', 'testing'],
            'keywords': ['software engineer', 'developer', 'programmer', 'devops', 'full stack', 'web developer', 'it support', 'software developer', 'data scientist', 'systems administrator', 'ux designer'],
        },
        'Healthcare & Medicine': {
            'categories': ['healthcare & medical', 'nursing', 'pharmacy'],
            'keywords': ['doctor', 'physician', 'nurse', 'surgeon', 'clinic', 'patient', 'mbbs', 'residency', 'medical officer', 'healthcare', 'dentist', 'therapist', 'paramedic', 'health worker'],
        },
        'Management': {
            'categories': ['management'],
            'keywords': ['manager', 'management', 'director', 'head of', 'operations manager', 'general manager', 'business manager', 'plant manager', 'senior management'],
        },
        'Finance & Accounting': {
            'categories': ['finance & accounting'],
            'keywords': ['accountant', 'accounting', 'financial analyst', 'auditor', 'banking', 'finance', 'cpa', 'cfo', 'tax analyst', 'bookkeeper'],
        },
        'Marketing & Sales': {
            'categories': ['marketing', 'sales'],
            'keywords': ['marketing', 'sales executive', 'sales manager', 'brand manager', 'seo', 'advertising', 'salesman', 'saleswoman', 'business development'],
        },
        'Human Resources': {
            'categories': ['human resources'],
            'keywords': ['recruiter', 'human resources', 'hr manager', 'talent acquisition', 'people operations'],
        },
        'Education & Teaching': {
            'categories': ['education & teaching'],
            'keywords': ['teacher', 'professor', 'instructor', 'educator', 'lecturer', 'tutor', 'principal', 'faculty'],
        },
        'Legal': {
            'categories': ['legal'],
            'keywords': ['lawyer', 'attorney', 'paralegal', 'legal counsel', 'advocate', 'solicitor', 'legal advisor'],
        },
        'Arts & Creative': {
            'categories': ['creative design', 'writing & content', 'media & communications'],
            'keywords': ['artist', 'designer', 'illustrator', 'creative director', 'photographer', 'musician', 'writer', 'editor', 'content creator', 'animator', 'videographer'],
        },
        'Engineering & Manufacturing': {
            'categories': ['engineering & manufacturing'],
            'keywords': ['engineer', 'engineering', 'manufacturing', 'technician', 'draftsman', 'site engineer', 'project engineer'],
        },
        'Science & Research': {
            'categories': ['science & research'],
            'keywords': ['scientist', 'researcher', 'research assistant', 'laboratory', 'biochemist', 'chemist', 'microbiologist'],
        },
        'Hospitality & Tourism': {
            'categories': ['hospitality & tourism'],
            'keywords': ['hotel', 'chef', 'restaurant', 'tourism', 'hospitality', 'food and beverage', 'receptionist', 'catering', 'barista'],
        },
        'Retail & Customer Service': {
            'categories': ['retail & customer service'],
            'keywords': ['retail', 'customer service', 'store manager', 'cashier', 'sales associate', 'help desk', 'support specialist'],
        },
        'Logistics & Supply Chain': {
            'categories': ['logistics & supply chain'],
            'keywords': ['logistics', 'supply chain', 'warehouse', 'procurement', 'dispatcher', 'freight'],
        },
        'Office Administration': {
            'categories': ['administrative support'],
            'keywords': ['administrative assistant', 'office administrator', 'executive assistant', 'secretary', 'receptionist', 'office assistant'],
        },
        'Beauty & Wellness': {
            'categories': ['beauty & wellness'],
            'keywords': ['beautician', 'makeup artist', 'hairstylist', 'hair stylist', 'aesthetician', 'esthetician', 'spa therapist', 'nail technician', 'salon', 'barber'],
        },
        'Construction & Trades': {
            'categories': ['construction & trades'],
            'keywords': ['construction', 'electrician', 'plumber', 'welder', 'carpenter', 'mason', 'foreman', 'contractor', 'technician'],
        },
        'Real Estate': {
            'categories': ['real estate'],
            'keywords': ['real estate', 'realtor', 'property manager', 'leasing agent', 'estate agent'],
        },
    }

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True

class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
