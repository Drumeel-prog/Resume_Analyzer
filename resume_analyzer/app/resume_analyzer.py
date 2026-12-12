import os
import json
import re
from collections import defaultdict
import PyPDF2 # type: ignore
from docx import Document # type: ignore

# Optional OCR dependencies - gracefully handle if not installed
try:
    import pdfplumber # type: ignore
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False

try:
    from pdf2image import convert_from_path # type: ignore
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False

try:
    import pytesseract # type: ignore
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

class ResumeAnalyzer:
    """Main resume analysis engine with ATS optimization"""
    
    # Professional action verbs for resume (any profession)
    ACTION_VERBS = [
        'achieved', 'improved', 'developed', 'designed', 'implemented',
        'led', 'managed', 'optimized', 'automated', 'created',
        'executed', 'delivered', 'launched', 'directed', 'spearheaded',
        'coordinated', 'accelerated', 'enhanced', 'established', 'expanded',
        'pioneered', 'streamlined', 'transformed', 'championed', 'boosted',
        'diagnosed', 'treated', 'counseled', 'taught', 'mentored',
        'trained', 'recruited', 'negotiated', 'audited', 'authored',
        'curated', 'facilitated', 'resolved', 'maintained', 'operated',
        'supervised', 'administered', 'planned', 'organized', 'presented'
    ]
    
    # ATS-critical keywords
    ATS_KEYWORDS = {
        'Technical': ['Technical skills', 'Proficient', 'Expert', 'Skilled', 'Proficiency'],
        'Impact': ['Improved', 'Increased', 'Reduced', 'Enhanced', 'Achieved', 'Generated', 'Delivered'],
        'Metrics': ['%', 'Percent', 'X-fold', 'Dollar', 'Revenue', 'Cost', 'Time', 'Efficiency'],
        'Leadership': ['Led', 'Managed', 'Directed', 'Oversaw', 'Supervised', 'Team', 'Project'],
        'Standards': ['ISO', 'Agile', 'Scrum', 'Best practice', 'Standard', 'Quality', 'Process']
    }
    
    def __init__(self, skills_database, job_roles, profession_fields=None):
        self.skills_database = skills_database
        self.job_roles = job_roles
        self.profession_fields = profession_fields or {}
        self.text = ""
        self.detected_skills = {}
        self.skill_categories = {}
        self.detected_profession = None
        self.sections = {
            'education': False,
            'experience': False,
            'projects': False,
            'contact_info': False,
            'summary': False
        }
        self.suggestions = []
        self.improvements = []
        self.job_recommendations = []
        self.score_breakdown = {
            'skills': 0,
            'keywords': 0,
            'sections': 0,
            'formatting': 0,
            'ats': 0
        }
        self.ats_issues = []
        self.word_count = 0
    
    def normalize_text(self, text):
        """Normalize and clean extracted text - LESS AGGRESSIVE for better preservation"""
        if not text:
            return text
        
        # Minimal normalization - preserve content!
        # Only fix obvious line break issues
        text = re.sub(r'\r\n', '\n', text)  # Windows line breaks to Unix
        text = re.sub(r'\r', '\n', text)    # Old Mac line breaks to Unix
        
        # Remove excessive consecutive blank lines (keep content)
        text = re.sub(r'\n\n\n+', '\n\n', text)
        
        # Clean up excessive spaces in lines but preserve structure
        lines = text.split('\n')
        cleaned_lines = [re.sub(r'[ \t]{2,}', ' ', line.rstrip()) for line in lines]
        
        # Rejoin - preserve most content
        normalized_text = '\n'.join(cleaned_lines)
        
        # Only remove dangerous unicode (not all unicode)
        # This preserves accented characters, etc.
        normalized_text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F]', '', normalized_text)
        
        return normalized_text.strip()

    def has_phone_number(self, text=None):
        """Return True when the text contains a likely phone number."""
        text_to_check = text if text is not None else self.text
        if not text_to_check:
            return False

        patterns = [
            r'(?<!\d)(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{2,4}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}(?!\d)',
            r'(?<!\d)\d{10}(?!\d)',
        ]
        return any(re.search(pattern, text_to_check) for pattern in patterns)
    
    def extract_text_from_pdf(self, file_path):
        """Extract text from PDF file with optional OCR fallback"""
        try:
            text = ""
            num_pages = 0
            extraction_attempts = []
            
            # Stage 1: Try pdfplumber if available (more robust)
            if PDFPLUMBER_AVAILABLE:
                try:
                    with pdfplumber.open(file_path) as pdf:
                        num_pages = len(pdf.pages)
                        
                        if num_pages == 0:
                            raise Exception("PDF has no pages")
                        
                        for page in pdf.pages:
                            try:
                                page_text = page.extract_text()
                                if page_text:
                                    text += page_text + "\n"
                            except Exception:
                                continue
                        
                        if text and len(text.strip()) >= 20:
                            extraction_attempts.append("pdfplumber")
                except Exception as e:
                    pass
            
            # Stage 2: Try PyPDF2 (always available, fallback)
            if not text or len(text.strip()) < 20:
                try:
                    with open(file_path, 'rb') as file:
                        pdf_reader = PyPDF2.PdfReader(file)
                        num_pages = len(pdf_reader.pages)
                        
                        if num_pages == 0:
                            raise Exception("PDF has no pages")
                        
                        for page_num in range(num_pages):
                            try:
                                page = pdf_reader.pages[page_num]
                                page_text = page.extract_text()
                                if page_text:
                                    text += page_text + "\n"
                            except Exception:
                                continue
                        
                        if text and len(text.strip()) >= 20:
                            extraction_attempts.append("PyPDF2")
                except Exception as e:
                    pass
            
            # Stage 3: Try OCR if available and still no text
            if (not text or len(text.strip()) < 20) and PDF2IMAGE_AVAILABLE and PYTESSERACT_AVAILABLE:
                try:
                    images = convert_from_path(file_path)
                    if num_pages == 0:
                        num_pages = len(images)
                    
                    for image in images:
                        try:
                            ocr_text = pytesseract.image_to_string(image)
                            if ocr_text:
                                text += ocr_text + "\n"
                        except Exception:
                            continue
                    
                    if text and len(text.strip()) >= 20:
                        extraction_attempts.append("OCR")
                except Exception as e:
                    pass
            
            # Check if we got any text
            if not text or len(text.strip()) < 20:
                error_msg = "Could not extract text from PDF. "
                
                if not extraction_attempts:
                    error_msg += "No extraction methods succeeded. "
                
                error_msg += "Possible causes: "
                causes = []
                
                if not PDFPLUMBER_AVAILABLE:
                    causes.append("pdfplumber not installed")
                if not PDF2IMAGE_AVAILABLE:
                    causes.append("pdf2image not installed")
                if not PYTESSERACT_AVAILABLE:
                    causes.append("pytesseract not installed")
                
                if causes:
                    error_msg += f"({', '.join(causes)}). "
                
                causes2 = [
                    "File may be corrupted",
                    "PDF is image-based and OCR not available",
                    "PDF is empty or blank",
                    "PDF has encoding issues"
                ]
                error_msg += f"Check: {', '.join(causes2)}"
                
                raise Exception(error_msg)
            
            # Normalize text
            text = self.normalize_text(text)
            
            if not text or len(text.strip()) < 20:
                raise Exception("Extracted text is too short or empty after processing")
            
            self.text = text
            return text, num_pages if num_pages > 0 else 1
            
        except Exception as e:
            raise Exception(str(e))
    
    def extract_text_from_docx(self, file_path):
        """Extract text from DOCX file"""
        try:
            doc = Document(file_path)
            text_parts = []
            
            # Extract from paragraphs
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)
            
            # Also extract from tables if present
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text_parts.append(cell.text)
            
            text = "\n".join(text_parts)
            
            if not text or len(text.strip()) < 50:
                raise Exception("No readable text extracted from DOCX")
            
            # Normalize text
            text = self.normalize_text(text)
            self.text = text
            return text, 1
        except Exception as e:
            raise Exception(f"Error extracting DOCX: {str(e)}")
    
    @staticmethod
    def _normalize_for_matching(text):
        """Normalize text/keywords so hyphen and slash variants match
        (e.g. 'problem-solving' ~ 'problem solving', 'ci/cd' ~ 'ci cd')."""
        return re.sub(r'[-/]', ' ', text.lower())

    def detect_skills(self):
        """Detect skills from resume text for any profession"""
        text_lower = self.text.lower()
        text_normalized = self._normalize_for_matching(self.text)
        detected = defaultdict(list)

        # Count frequency of each skill
        for category, keywords in self.skills_database.items():
            found_skills = []
            for keyword in keywords:
                # Word-boundary matching on normalized text so multi-word,
                # hyphenated and slashed keywords all match reliably.
                pattern = r'\b' + re.escape(self._normalize_for_matching(keyword)) + r'\b'
                matches = len(re.findall(pattern, text_normalized))
                if matches == 0:
                    # Fallback: raw match (handles keywords with dots like node.js)
                    matches = len(re.findall(r'\b' + re.escape(keyword) + r'\b', text_lower))
                if matches > 0:
                    found_skills.append({
                        'name': keyword,
                        'frequency': matches
                    })

            if found_skills:
                detected[category] = found_skills
                self.skill_categories[category] = True

        self.detected_skills = detected
        return detected

    def detect_profession(self):
        """Detect which profession/field the resume belongs to.

        Scores each profession field by detected skill categories (weight 3)
        plus job-title/industry keyword hits (top of resume weight 3, rest 1).
        Returns the best matching field name, or None.
        """
        if not self.profession_fields or not self.text:
            self.detected_profession = None
            return None

        text_lower = self.text.lower()
        title_region = text_lower[:400]
        best_field = None
        best_score = 0

        for field, spec in self.profession_fields.items():
            score = 0
            for category in spec.get('categories', []):
                if category in self.skill_categories:
                    score += 3
            for keyword in spec.get('keywords', []):
                pattern = r'\b' + re.escape(keyword) + r'\b'
                if re.search(pattern, title_region):
                    score += 3
                elif re.search(pattern, text_lower):
                    score += 1
            if score > best_score:
                best_score = score
                best_field = field

        self.detected_profession = best_field if best_score > 0 else None
        return self.detected_profession
    
    def analyze_sections(self):
        """Analyze resume sections"""
        text_lower = self.text.lower()
        
        # Education section
        education_patterns = [
            r'\beducation\b',
            r'\bdegree\b',
            r'\b(bachelor|master|phd|mba|mbbs|md|bds|bpharm|bnursing|diploma|juris doctor|associate)\b',
            r'\buniversity\b',
            r'\bcollege\b',
            r'\b(certification|certificate|license|licensure)\b',
        ]
        self.sections['education'] = any(
            re.search(pattern, text_lower) for pattern in education_patterns
        )
        
        # Experience section
        experience_patterns = [
            r'\bwork experience\b',
            r'\bexperience\b',
            r'\bemployment\b',
            r'\bworked(?:\s+at)?\b',
            r'\b(clinical|professional|work|teaching|practical)\s+experience\b',
            r'\binternship\b',
            r'\bposition\b',
            r'\bemployment history\b',
        ]
        self.sections['experience'] = any(
            re.search(pattern, text_lower) for pattern in experience_patterns
        )
        
        # Projects section
        projects_patterns = [
            r'\bproject(?:s)?\b',
            r'\bportfolio\b',
        ]
        self.sections['projects'] = any(
            re.search(pattern, text_lower) for pattern in projects_patterns
        )
        
        # Contact info
        has_email = bool(re.search(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b', self.text))
        has_phone = self.has_phone_number(self.text)
        has_linkedin = bool(re.search(r'\blinkedin\.com/in\b', self.text))
        self.sections['contact_info'] = has_email or has_phone or has_linkedin
        
        # Summary section
        summary_patterns = [
            r'\bsummary\b',
            r'\bobjective\b',
            r'\bprofessional summary\b',
        ]
        self.sections['summary'] = any(
            re.search(pattern, text_lower) for pattern in summary_patterns
        )
        
        return self.sections
    
    def calculate_score(self):
        """Calculate comprehensive resume score out of 100"""
        score = 0
        
        # Validate we have text
        if not self.text or len(self.text.strip()) < 50:
            # Return minimal scores if no text extracted
            self.word_count = 0
            # Ensure all breakdown scores are 0
            self.score_breakdown = {
                'skills': 0,
                'keywords': 0,
                'sections': 0,
                'formatting': 0,
                'ats': 0
            }
            return 0
        
        # Word count
        self.word_count = len(self.text.split())
        
        # Initialize breakdown
        self.score_breakdown = {}
        
        # Skills score (25 points max)
        if self.detected_skills:
            num_categories = len(self.detected_skills)
            # Reward more skill categories, up to 5
            skills_score = min(25, num_categories * 5)
            self.score_breakdown['skills'] = skills_score
            score += skills_score
        else:
            self.score_breakdown['skills'] = 0
        
        # Sections score (25 points max)
        sections_count = sum(1 for v in self.sections.values() if v)
        sections_score = (sections_count / 5) * 25
        self.score_breakdown['sections'] = int(sections_score)
        score += int(sections_score)
        
        # Keywords score
        keyword_score = self._calculate_keyword_score()
        self.score_breakdown['keywords'] = keyword_score
        score += keyword_score
        
        # Formatting score
        formatting_score = self._calculate_formatting_score()
        self.score_breakdown['formatting'] = formatting_score
        score += formatting_score
        
        # ATS optimization score
        ats_score = self.analyze_ats_compatibility()
        ats_base = int((ats_score / 100) * 20)
        self.score_breakdown['ats'] = ats_base
        score += ats_base
        
        return min(100, int(score))
    
    def _calculate_keyword_score(self):
        """Calculate keyword relevance score with action verbs and impact metrics"""
        text_lower = self.text.lower()
        score = 0
        max_score = 20
        
        # 1. Count action verbs (max 8 points)
        action_verb_count = 0
        for verb in self.ACTION_VERBS:
            pattern = r'\b' + verb + r'\b'
            matches = len(re.findall(pattern, text_lower))
            if matches > 0:
                action_verb_count += min(2, matches)  # Count max 2 per verb
        
        action_verb_score = min(8, action_verb_count)
        score += action_verb_score
        
        # 2. Check for impact metrics (max 6 points)
        metric_patterns = [
            r'\b\d+%?(?:\s+percent)?\b',  # Any percentage
            r'\$\d+(?:[KMB])?',  # Dollar amounts
            r'\b\d+x\b',  # Multiplication
            r'\bimproved\b.*?\b(?:by|to)\b',  # Improvement statements
            r'\bincrease[d]?\b.*?\b(?:by|to)\b',  # Growth metrics
        ]
        
        metric_score = 0
        for pattern in metric_patterns:
            if re.search(pattern, text_lower):
                metric_score += 1
        metric_score = min(6, metric_score * 2)
        score += metric_score
        
        # 3. Check for professional keywords (max 6 points)
        professional_keywords = [
            'leadership', 'management', 'collaboration', 'teamwork',
            'communication', 'problem-solving', 'analytical', 'strategic',
            'innovative', 'efficient', 'customer', 'quality'
        ]
        
        keyword_score = 0
        for keyword in professional_keywords:
            if re.search(r'\b' + keyword + r'\b', text_lower):
                keyword_score += 1
        keyword_score = min(6, keyword_score)
        score += keyword_score
        
        return min(max_score, int(score))
    
    def _calculate_formatting_score(self):
        """Calculate formatting score - LENIENT VERSION for all resume types"""
        score = 0
        max_score = 15
        
        # Handle empty text
        if not self.text or len(self.text.strip()) < 50:
            return 0
        
        text_lower = self.text.lower()
        
        # IMPORTANT: Modern resumes from Canva/Word may not extract perfectly
        # This scorer is lenient to reward ANY properly styled resume
        
        # 1. BASELINE: Has any substantial content (3 points)
        # Even poorly extracted modern resumes should get points
        text_len = len(self.text)
        if text_len > 500:
            score += 3
        elif text_len > 300:
            score += 2
        elif text_len > 100:
            score += 1
        
        # 2. Has contact info (phone OR email) - LENIENT (2 points)
        has_email = bool(re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', self.text))
        has_phone = self.has_phone_number(self.text)
        
        if has_email or has_phone:
            score += 2
        
        # 3. Has some structure indicators (3 points)
        # Multiple structure detection methods for flexibility
        lines = self.text.split('\n')
        non_empty_lines = [l.strip() for l in lines if l.strip()]
        
        structure_points = 0
        # Method A: Line breaks
        if len(non_empty_lines) >= 5:
            structure_points += 2
        elif len(non_empty_lines) >= 3:
            structure_points += 1
        
        # Method B: Bullets/dashes (alternative to line breaks)
        bullet_count = len(re.findall(r'[•\-\*]', self.text))
        if bullet_count >= 3:
            structure_points = max(structure_points, 2)
        elif bullet_count >= 1:
            structure_points = max(structure_points, 1)
        
        # Method C: Multiple sentences with proper spacing
        sentence_count = len(re.findall(r'[.!?]', self.text))
        if sentence_count >= 5:
            structure_points = max(structure_points, 2)
        
        score += min(structure_points, 3)
        
        # 4. Has work/education keywords (2 points)
        # LENIENT - just check for any typical resume keywords
        resume_keywords = [
            r'\bexperience\b',
            r'\beducation\b',
            r'\bwork\b',
            r'\bjob\b',
            r'\bskills\b',
            r'\bproject\b',
            r'\bcompany\b',
            r'\buniversity\b',
            r'\bcollege\b',
            r'\bgrad\b'
        ]
        
        keyword_count = 0
        for keyword_pattern in resume_keywords:
            if re.search(keyword_pattern, text_lower):
                keyword_count += 1
        
        if keyword_count >= 3:
            score += 2
        elif keyword_count >= 1:
            score += 1
        
        # 5. Has decent length content (3 points)
        # More generous - modern resumes might be more compact visually
        if text_len > 800:
            score += 3
        elif text_len > 500:
            score += 2
        elif text_len > 250:
            score += 1
        
        # 6. Not overly problematic (2 points)
        # Only penalize truly bad extraction, not modern formatting
        problematic_chars = len(re.findall(r'[©®™]', self.text))
        
        if problematic_chars == 0:
            score += 2
        elif problematic_chars <= 1:
            score += 1
        
        # BONUS: Has some professional content indicators (2 points)
        professional_indicators = [
            r'(developed|created|managed|led|designed|built|implemented)',
            r'(improved|increased|reduced|optimized|enhanced|achieved)',
            r'[0-9]+\s*(%|years?|projects?|team)',
        ]
        
        pro_score = 0
        for indicator in professional_indicators:
            if re.search(indicator, text_lower):
                pro_score += 1
        
        if pro_score >= 2:
            score += 2
        elif pro_score >= 1:
            score += 1
        
        return min(max_score, int(score))
    
    def analyze_ats_compatibility(self):
        """Comprehensive ATS compatibility analysis"""
        ats_score = 0
        self.ats_issues = []
        text_lower = self.text.lower()
        
        # 1. Contact Information (10 points)
        has_email = bool(re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', self.text))
        has_phone = self.has_phone_number(self.text)
        
        if has_email and has_phone:
            ats_score += 10
        elif has_email or has_phone:
            ats_score += 5
            if not has_email:
                self.ats_issues.append("Add your email address for better ATS parsing")
            if not has_phone:
                self.ats_issues.append("Add your phone number to contact information")
        else:
            self.ats_issues.append("Include email and phone number in contact section")
        
        # 2. Clear Section Headers (15 points)
        standard_sections = {
            'summary': [r'\bprofessional summary\b', r'\bobjectiv', r'\bsummary\b'],
            'skills': [r'\bskill', r'\bcompetenc'],
            'experience': [r'\bwork experience\b', r'\bexperience\b', r'\bprofessional experience\b'],
            'education': [r'\beducation\b', r'\bacademic']
        }
        
        sections_found = 0
        for section, patterns in standard_sections.items():
            if any(re.search(pattern, text_lower) for pattern in patterns):
                sections_found += 1
                self.sections[section] = True
        
        ats_score += (sections_found / 4) * 15
        
        if sections_found < 3:
            self.ats_issues.append(f"Add clear section headers (use standard: Summary, Skills, Experience, Education)")
        
        # 3. Education Section (10 points)
        if self.sections['education']:
            ats_score += 10
        else:
            self.ats_issues.append("Include an Education section with degree type, institution, and graduation year")
        
        # 4. Work Experience (10 points)
        if self.sections['experience']:
            # Check for company names and dates
            has_dates = bool(re.search(r'\b(20\d{2}|Present)\b', self.text))
            if has_dates:
                ats_score += 10
            else:
                ats_score += 5
                self.ats_issues.append("Add employment dates (e.g., Jan 2020 - Present) for better ATS parsing")
        else:
            self.ats_issues.append("Include a Work Experience section with job titles and companies")
        
        # 5. Skills Section Quality (10 points)
        if len(self.detected_skills) >= 5:
            ats_score += 10
        elif len(self.detected_skills) >= 3:
            ats_score += 6
            self.ats_issues.append("Expand your skills section - add more relevant professional skills")
        else:
            self.ats_issues.append("Create a dedicated Skills section with 5+ relevant skills for your profession")
        
        # 6. Formatting & Compatibility (15 points)
        # Check for problematic elements
        has_tables = bool(re.search(r'\t', self.text[:500]))
        has_special_chars = bool(re.search(r'[©®™]', self.text))
        
        formatting_points = 15
        if has_tables:
            formatting_points -= 7
            self.ats_issues.append("Avoid using tables - use bullet points instead for ATS compatibility")
        if has_special_chars:
            formatting_points -= 5
            self.ats_issues.append("Remove special characters (©, ®, ™) that ATS systems may not parse")
        
        # Check for bullet points
        if re.search(r'[•\-\*]', self.text):
            formatting_points += 5
        
        ats_score += formatting_points
        
        # 7. Keyword Density (10 points)
        keyword_score = 0
        for category, keywords in self.ATS_KEYWORDS.items():
            for keyword in keywords:
                if re.search(r'\b' + re.escape(keyword) + r'\b', text_lower, re.IGNORECASE):
                    keyword_score += 1
        
        ats_score += min(10, int((keyword_score / 10) * 10))
        
        # 8. Length & Content Quality (10 points)
        word_count = len(self.text.split())
        if 500 <= word_count <= 2000:
            ats_score += 10
        elif 300 <= word_count < 500:
            ats_score += 5
            self.ats_issues.append("Expand your resume with more details - aim for 500+ words")
        elif word_count > 2000:
            ats_score += 8
            self.ats_issues.append("Consider condensing your resume - keep it under 2 pages")
        else:
            self.ats_issues.append("Add more content to your resume for better ATS parsing")
        
        # 9. Action Verbs (5 points)
        action_verb_count = 0
        for verb in self.ACTION_VERBS:
            matches = len(re.findall(r'\b' + verb + r'\b', text_lower))
            action_verb_count += min(3, matches)
        
        if action_verb_count >= 10:
            ats_score += 5
        elif action_verb_count >= 5:
            ats_score += 3
        elif action_verb_count > 0:
            ats_score += 1
        else:
            self.ats_issues.append("Use action verbs (Developed, Led, Managed, Improved) to describe achievements")
        
        # 10. Metrics & Impact (5 points)
        if re.search(r'\b\d+%\b|\bincrease[d]?\b|\bimprove[d]?\b|\bsave[d]?\b|\bgenerate[d]?\b', text_lower):
            ats_score += 5
        else:
            self.ats_issues.append("Include quantifiable results and metrics (e.g., increased by 25%, saved $50K)")
        
        return min(100, int(ats_score))
    
    def generate_suggestions(self):
        """Generate professional improvement suggestions"""
        suggestions = []
        text_lower = self.text.lower()
        
        # 1. Content & Keywords Suggestions
        if len(self.detected_skills) < 5:
            suggestions.append("Add more relevant skills - aim for 5+ skill categories to improve ATS compatibility")
        
        if not self.sections['summary']:
            suggestions.append("Create a Professional Summary (3-4 lines) highlighting your top achievements and target roles")
        
        if not self.sections['projects']:
            suggestions.append("Add a Projects section showcasing 2-3 key projects with specific technologies and results")
        
        # 2. Action Verbs & Impact
        action_verb_count = sum(
            len(re.findall(r'\b' + verb + r'\b', text_lower)) 
            for verb in self.ACTION_VERBS
        )
        
        if action_verb_count < 5:
            suggestions.append("Use strong action verbs: Developed, Led, Achieved, Optimized, Automated, Implemented (use at least once per position)")
        
        # 3. Metrics & Quantifiable Results
        if not re.search(r'\b\d+%\b|\bincrease[d]?\b.*\d+|\bimprove[d]?\b.*\d+|\$\d+[KM]?\b', text_lower):
            suggestions.append("Include quantifiable achievements: percentages, revenue figures, time saved, or efficiency gains (e.g., 'Improved performance by 35%')")
        
        # 4. Experience Details
        if len(re.findall(r'\b(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|20\d{2})\b', self.text, re.IGNORECASE)) < 2:
            suggestions.append("Include employment dates (Month Year - Month Year format) for all positions")
        
        # 5. Length & Comprehensiveness
        if self.word_count < 400:
            suggestions.append("Expand your resume with more details - aim for 400-800 words total")
        elif self.word_count > 2000:
            suggestions.append("Consider condensing your resume to 1-2 pages - remove outdated positions")
        
        # 6. Formatting
        if not re.search(r'[•\-\*]', self.text):
            suggestions.append("Use bullet points to present information - makes resume readable for both ATS and recruiters")
        
        # 7. Skills Presentation
        if 'skills' not in text_lower:
            suggestions.append("Create a dedicated 'Skills' section organizing skills by category (Professional, Technical, Languages, Tools, etc.)")
        
        # 8. Grammar & Professional Tone
        if re.search(r'\b(i |me |my |we |you )\b', text_lower):
            suggestions.append("Eliminate personal pronouns (I, me, you) - use action verbs instead (e.g., 'Managed' instead of 'I managed')")
        
        # 9. Education Details
        if self.sections['education'] and not re.search(r'\b(B\.?S\.?|B\.?A\.?|M\.?S\.?|M\.?A\.?|MBA|Ph\.?D\.?)\b', self.text):
            suggestions.append("Specify degree type (B.S., B.A., M.B.A., etc.) and graduation year in Education section")
        
        # 10. Contact Information Quality
        if not re.search(r'linkedin\.com/in', text_lower, re.IGNORECASE):
            suggestions.append("Add LinkedIn profile URL to improve professional credibility and ATS matching")
        
        # 11. Job-Specific Keywords
        if len(self.detected_skills) > 0:
            suggestions.append("Ensure resume keywords match your target job description for better ATS ranking")
        
        # 12. ATS Formatting Issues
        if re.search(r'\t', self.text):
            suggestions.append("Remove tables and tabs - use bullet points and line breaks for ATS compatibility")
        
        # Add ATS-specific issues
        suggestions.extend(self.ats_issues)
        
        # Remove duplicates and limit to 10 most important
        suggestions = list(dict.fromkeys(suggestions))[:10]
        self.suggestions = suggestions
        return suggestions
    
    def generate_improvements(self):
        """Generate specific resume improvement recommendations"""
        improvements = []
        
        if self.word_count < 400:
            improvements.append({
                'category': 'Content Expansion',
                'current': f'{self.word_count} words',
                'target': '400-800 words',
                'recommendation': 'Add more detail about achievements and responsibilities in each position'
            })
        
        if not self.sections['summary']:
            improvements.append({
                'category': 'Professional Summary',
                'current': 'Missing',
                'target': '3-4 line summary',
                'recommendation': 'Create compelling summary highlighting years of experience, key skills, and career goals'
            })
        
        action_verb_count = sum(
            len(re.findall(r'\b' + verb + r'\b', self.text.lower())) 
            for verb in self.ACTION_VERBS
        )
        
        if action_verb_count < 5:
            improvements.append({
                'category': 'Action Verbs',
                'current': f'{action_verb_count} action verbs',
                'target': '10+ action verbs',
                'recommendation': 'Replace passive voice with strong action verbs: Developed, Led, Achieved, Optimized, Accelerated'
            })
        
        if not re.search(r'\b\d+%\b|\bincrease[d]?\b', self.text.lower()):
            improvements.append({
                'category': 'Quantifiable Results',
                'current': 'Not specified',
                'target': 'With metrics',
                'recommendation': 'Add specific numbers to achievements: "Increased sales by 25%" or "Reduced processing time by 3 hours daily"'
            })
        
        self.improvements = improvements
        return improvements
    
    def recommend_job_roles(self):
        """Recommend job roles based on detected skills and profession field"""
        recommendations = []
        # Category keys plus individual skill names for finer matching
        skill_names = set(self.skill_categories.keys())
        for skills in self.detected_skills.values():
            for item in skills:
                skill_names.add(item['name'].lower())

        for role_key, role_info in self.job_roles.items():
            required_skills = role_info['skills']
            matched = [s for s in required_skills if s in skill_names]
            match_percentage = (len(matched) / len(required_skills)) * 100 if required_skills else 0

            # Profession match boosts the score so roles from the resume's
            # own field are recommended even with partial skill overlap
            role_field = role_info.get('field')
            field_match = bool(role_field and self.detected_profession and role_field == self.detected_profession)
            if field_match:
                match_percentage = min(100, match_percentage + 30)

            # Roles from other professions need a strong skill overlap (>=70%)
            # so weak incidental matches don't appear
            threshold = 50 if field_match else 70
            if match_percentage >= threshold:
                recommendations.append({
                    'title': role_info['description'],
                    'match_percentage': int(match_percentage),
                    'matched_skills': [s for s in required_skills if s in skill_names],
                    'field': role_field or ''
                })

        # Fallback 1: top roles from the detected profession even below 50%
        if len(recommendations) < 3 and self.detected_profession:
            seen = {r['title'] for r in recommendations}
            for role_key, role_info in self.job_roles.items():
                if role_info.get('field') != self.detected_profession:
                    continue
                if role_info['description'] in seen:
                    continue
                required_skills = role_info['skills']
                matched = [s for s in required_skills if s in skill_names]
                match_percentage = (len(matched) / len(required_skills)) * 100 if required_skills else 0
                if match_percentage <= 0 and not matched:
                    # Still recommend the field's core roles with a baseline score
                    match_percentage = 25
                recommendations.append({
                    'title': role_info['description'],
                    'match_percentage': int(min(100, match_percentage + 30)),
                    'matched_skills': matched,
                    'field': role_info.get('field', '')
                })
                if len(recommendations) >= 5:
                    break

        # Fallback 2: any role with a non-zero skill overlap
        if not recommendations:
            for role_key, role_info in self.job_roles.items():
                required_skills = role_info['skills']
                matched = [s for s in required_skills if s in skill_names]
                if not matched:
                    continue
                match_percentage = (len(matched) / len(required_skills)) * 100
                recommendations.append({
                    'title': role_info['description'],
                    'match_percentage': int(match_percentage),
                    'matched_skills': matched,
                    'field': role_info.get('field', '')
                })

        # Sort: roles from the detected profession first, then by match %
        recommendations.sort(
            key=lambda x: (
                1 if (self.detected_profession and x.get('field') == self.detected_profession) else 0,
                len(x['matched_skills']),
                x['match_percentage']
            ),
            reverse=True
        )
        self.job_recommendations = recommendations[:5]
        return self.job_recommendations
    
    def analyze(self, file_path):
        """Main analyze method - orchestrates all analysis"""
        try:
            # Extract text based on file type
            file_ext = os.path.splitext(file_path)[1].lower()
            
            if file_ext == '.pdf':
                text, num_pages = self.extract_text_from_pdf(file_path)
            elif file_ext in ['.docx', '.doc']:
                text, num_pages = self.extract_text_from_docx(file_path)
            else:
                raise ValueError("Unsupported file format. Please use PDF or DOCX.")
            
            # Verify we have extracted text
            if not text or len(text.strip()) < 50:
                return {
                    'success': False,
                    'error': 'Could not extract readable text from resume. Please ensure the file is not corrupted and contains visible text.'
                }
            
            # Perform analysis
            self.detect_skills()
            self.detect_profession()
            self.analyze_sections()
            resume_score = self.calculate_score()
            ats_score = self.analyze_ats_compatibility()
            self.generate_suggestions()
            self.generate_improvements()
            self.recommend_job_roles()
            
            return {
                'success': True,
                'resume_score': resume_score,
                'ats_score': ats_score,
                'detected_profession': self.detected_profession,
                'detected_skills': self.detected_skills,
                'skill_categories': self.skill_categories,
                'sections': self.sections,
                'suggestions': self.suggestions,
                'improvements': self.improvements,
                'job_recommendations': self.job_recommendations,
                'score_breakdown': self.score_breakdown,
                'num_pages': num_pages,
                'word_count': self.word_count,
                'ats_issues': self.ats_issues
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Analysis failed: {str(e)}'
            }
