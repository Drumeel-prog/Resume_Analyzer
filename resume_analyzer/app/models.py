from app import db
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import json


class User(UserMixin, db.Model):
    """User account model for authentication and resume ownership"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # One user -> many resumes. Deleting a user cleans up their resumes.
    resumes = db.relationship(
        'Resume',
        backref='owner',
        lazy='dynamic',
        cascade='all, delete-orphan'
    )

    def set_password(self, password):
        """Hash and store a password. Plain text is never saved."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify a plain-text password against the stored hash"""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """Convert model to dictionary (safe for API responses - no password)"""
        return {
            'id': self.id,
            'full_name': self.full_name,
            'email': self.email,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'resume_count': self.resumes.count()
        }

    def __repr__(self):
        return f'<User {self.email}>'


class ChatSession(db.Model):
    """Chat session model for per-user persistent conversations"""
    __tablename__ = 'chat_sessions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False, default='New Chat')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    messages = db.relationship(
        'ChatMessage',
        backref='session',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='ChatMessage.created_at'
    )

    user = db.relationship('User', backref=db.backref('chat_sessions', lazy='dynamic', cascade='all, delete-orphan'))

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'message_count': self.messages.count()
        }

    def __repr__(self):
        return f'<ChatSession {self.id} User {self.user_id}>'


class ChatMessage(db.Model):
    """Individual message within a chat session"""
    __tablename__ = 'chat_messages'

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('chat_sessions.id'), nullable=False, index=True)
    role = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'session_id': self.session_id,
            'role': self.role,
            'content': self.content,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f'<ChatMessage {self.id} Session {self.session_id} Role {self.role}>'


class Resume(db.Model):
    """Resume model for storing analysis results"""
    __tablename__ = 'resumes'
    
    id = db.Column(db.Integer, primary_key=True)

    # Owner of this resume. Nullable so pre-existing resumes (uploaded before
    # authentication existed) remain valid; new uploads always set this.
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True)

    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    
    # Content
    text_content = db.Column(db.Text, nullable=True)
    
    # Analysis results
    resume_score = db.Column(db.Integer, default=0)
    ats_score = db.Column(db.Integer, default=0)
    word_count = db.Column(db.Integer, default=0)
    detected_profession = db.Column(db.String(100), nullable=True)
    
    # Skills (stored as JSON)
    detected_skills = db.Column(db.Text, default='{}')  # JSON string
    skill_categories = db.Column(db.Text, default='{}')  # JSON string
    
    # Sections analysis
    has_education = db.Column(db.Boolean, default=False)
    has_experience = db.Column(db.Boolean, default=False)
    has_projects = db.Column(db.Boolean, default=False)
    has_contact_info = db.Column(db.Boolean, default=False)
    has_summary = db.Column(db.Boolean, default=False)
    
    # Suggestions and improvements (stored as JSON)
    suggestions = db.Column(db.Text, default='[]')  # JSON string
    improvements = db.Column(db.Text, default='[]')  # JSON string
    ats_issues = db.Column(db.Text, default='[]')  # JSON string
    
    # Job recommendations (stored as JSON list)
    job_recommendations = db.Column(db.Text, default='[]')  # JSON string
    
    # Score breakdown
    score_breakdown = db.Column(db.Text, default='{}')  # JSON string
    
    # Metadata
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    file_size = db.Column(db.Integer)  # in bytes
    pages = db.Column(db.Integer, default=1)
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'filename': self.original_filename,
            'resume_score': self.resume_score,
            'ats_score': self.ats_score,
            'word_count': self.word_count,
            'detected_profession': self.detected_profession,
            'detected_skills': json.loads(self.detected_skills) if self.detected_skills else {},
            'skill_categories': json.loads(self.skill_categories) if self.skill_categories else [],
            'has_education': self.has_education,
            'has_experience': self.has_experience,
            'has_projects': self.has_projects,
            'has_contact_info': self.has_contact_info,
            'has_summary': self.has_summary,
            'suggestions': json.loads(self.suggestions) if self.suggestions else [],
            'improvements': json.loads(self.improvements) if self.improvements else [],
            'ats_issues': json.loads(self.ats_issues) if self.ats_issues else [],
            'job_recommendations': json.loads(self.job_recommendations) if self.job_recommendations else [],
            'score_breakdown': json.loads(self.score_breakdown) if self.score_breakdown else {},
            'upload_date': self.upload_date.isoformat(),
            'file_size': self.file_size,
            'pages': self.pages
        }
