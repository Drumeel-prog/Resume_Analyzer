from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, send_file, flash
from flask_login import login_required, current_user
from app import db
from app.models import Resume, User, ChatSession, ChatMessage
from app.auth import EMAIL_REGEX
from app.resume_analyzer import ResumeAnalyzer
from app.storage import get_storage
from config import Config
import os
import json

# Create blueprints
main_bp = Blueprint('main', __name__)
api_bp = Blueprint('api', __name__)

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

@main_bp.route('/')
def index():
    """Home page. Shows the current user's own recent resumes when logged
    in, or general marketing content when not - never other users' data."""
    if current_user.is_authenticated:
        recent_resumes = Resume.query.filter_by(user_id=current_user.id) \
            .order_by(Resume.upload_date.desc()).limit(5).all()
    else:
        recent_resumes = []
    return render_template('index.html', recent_resumes=recent_resumes)

@main_bp.route('/upload')
@login_required
def upload_page():
    """Resume upload page"""
    return render_template('upload.html')

@main_bp.route('/results/<int:resume_id>')
@login_required
def results(resume_id):
    """Results analysis page"""
    resume = Resume.query.get_or_404(resume_id)
    if resume.user_id != current_user.id:
        return render_template('403.html'), 403
    return render_template('results.html', resume_id=resume_id)

@main_bp.route('/dashboard')
@login_required
def dashboard():
    """Dashboard showing the current user's own analyses only"""
    page = request.args.get('page', 1, type=int)
    resumes = Resume.query.filter_by(user_id=current_user.id) \
        .order_by(Resume.upload_date.desc()).paginate(page=page, per_page=10)
    
    # Calculate statistics scoped to this user
    own_resumes = Resume.query.filter_by(user_id=current_user.id)
    total_analyses = own_resumes.count()
    avg_score = db.session.query(db.func.avg(Resume.resume_score)) \
        .filter(Resume.user_id == current_user.id).scalar() or 0
    avg_ats = db.session.query(db.func.avg(Resume.ats_score)) \
        .filter(Resume.user_id == current_user.id).scalar() or 0
    
    return render_template('dashboard.html', 
                          resumes=resumes,
                          total_analyses=int(total_analyses),
                          avg_score=round(avg_score, 1),
                          avg_ats=round(avg_ats, 1))

@main_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User profile page - update name/email, change password, view stats"""
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'update_info':
            full_name = request.form.get('full_name', '').strip()
            email = request.form.get('email', '').strip().lower()

            errors = []
            if not full_name:
                errors.append('Full name is required.')
            if not email or not EMAIL_REGEX.match(email):
                errors.append('Please enter a valid email address.')
            elif User.query.filter(User.email == email, User.id != current_user.id).first():
                errors.append('That email is already used by another account.')

            if errors:
                for error in errors:
                    flash(error, 'error')
            else:
                current_user.full_name = full_name
                current_user.email = email
                db.session.commit()
                flash('Profile updated successfully.', 'success')

            return redirect(url_for('main.profile'))

        elif action == 'change_password':
            current_password = request.form.get('current_password', '')
            new_password = request.form.get('new_password', '')
            confirm_new_password = request.form.get('confirm_new_password', '')

            if not current_user.check_password(current_password):
                flash('Current password is incorrect.', 'error')
            elif len(new_password) < 6:
                flash('New password must be at least 6 characters long.', 'error')
            elif new_password != confirm_new_password:
                flash('New passwords do not match.', 'error')
            else:
                current_user.set_password(new_password)
                db.session.commit()
                flash('Password changed successfully.', 'success')

            return redirect(url_for('main.profile'))

    # Statistics scoped to this user only
    own = Resume.query.filter_by(user_id=current_user.id)
    total_resumes = own.count()
    avg_score = db.session.query(db.func.avg(Resume.resume_score)) \
        .filter(Resume.user_id == current_user.id).scalar() or 0
    avg_ats = db.session.query(db.func.avg(Resume.ats_score)) \
        .filter(Resume.user_id == current_user.id).scalar() or 0

    return render_template(
        'profile.html',
        total_resumes=total_resumes,
        avg_score=round(avg_score, 1),
        avg_ats=round(avg_ats, 1)
    )

@api_bp.route('/upload', methods=['POST'])
@login_required
def api_upload():
    """API endpoint for file upload"""
    try:
        # Check if file is in request
        if 'resume' not in request.files:
            return jsonify({'success': False, 'error': 'No file provided'}), 400
        
        file = request.files['resume']
        
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'error': 'Invalid file type. Please upload PDF or DOCX'}), 400
        
        # Save file through the storage abstraction (local disk today,
        # swappable for S3/Cloudinary/Azure later - see app/storage.py)
        storage = get_storage()
        file_path = storage.save(file, file.filename)
        
        # Get file size
        file_size = os.path.getsize(file_path)
        
        # Verify file was saved and is readable
        if file_size == 0:
            storage.delete(file_path)
            return jsonify({'success': False, 'error': 'File upload failed - file is empty'}), 400
        
        # Analyze resume
        analyzer = ResumeAnalyzer(
            Config.SKILLS_DATABASE,
            Config.JOB_ROLES,
            getattr(Config, 'PROFESSION_FIELDS', None)
        )
        analysis_result = analyzer.analyze(file_path)
        
        if not analysis_result['success']:
            # Keep file for debugging, but return error
            return jsonify({
                'success': False, 
                'error': analysis_result.get('error', 'Analysis failed')
            }), 400
        
        # Save to database, owned by the currently logged-in user
        resume = Resume(
            user_id=current_user.id,
            filename=os.path.basename(file_path),
            original_filename=file.filename,
            file_path=file_path,
            text_content=analyzer.text,
            resume_score=analysis_result['resume_score'],
            ats_score=analysis_result['ats_score'],
            word_count=analysis_result.get('word_count', 0),
            detected_profession=analysis_result.get('detected_profession'),
            detected_skills=json.dumps({k: [item['name'] for item in v] for k, v in analysis_result['detected_skills'].items()}),
            skill_categories=json.dumps(list(analysis_result['skill_categories'].keys())),
            has_education=analysis_result['sections'].get('education', False),
            has_experience=analysis_result['sections'].get('experience', False),
            has_projects=analysis_result['sections'].get('projects', False),
            has_contact_info=analysis_result['sections'].get('contact_info', False),
            has_summary=analysis_result['sections'].get('summary', False),
            suggestions=json.dumps(analysis_result['suggestions']),
            improvements=json.dumps(analysis_result.get('improvements', [])),
            ats_issues=json.dumps(analysis_result.get('ats_issues', [])),
            job_recommendations=json.dumps(analysis_result['job_recommendations']),
            score_breakdown=json.dumps(analysis_result.get('score_breakdown', {})),
            file_size=file_size,
            pages=analysis_result.get('num_pages', 1)
        )
        
        db.session.add(resume)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'resume_id': resume.id,
            'message': 'Resume uploaded and analyzed successfully'
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@api_bp.route('/resume/<int:resume_id>', methods=['GET'])
@login_required
def api_get_resume(resume_id):
    """API endpoint to get resume analysis details - owner only"""
    try:
        resume = Resume.query.get_or_404(resume_id)
        if resume.user_id != current_user.id:
            return jsonify({'success': False, 'error': 'You do not have access to this resume'}), 403
        return jsonify(resume.to_dict())
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@api_bp.route('/resume/<int:resume_id>', methods=['DELETE'])
@login_required
def api_delete_resume(resume_id):
    """API endpoint to delete a resume - owner only"""
    try:
        resume = Resume.query.get_or_404(resume_id)
        if resume.user_id != current_user.id:
            return jsonify({'success': False, 'error': 'You do not have access to this resume'}), 403
        
        # Delete file through the storage abstraction
        get_storage().delete(resume.file_path)
        
        # Delete from database
        db.session.delete(resume)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Resume deleted successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@api_bp.route('/statistics', methods=['GET'])
@login_required
def api_statistics():
    """API endpoint for statistics - scoped to the current user"""
    try:
        own = Resume.query.filter_by(user_id=current_user.id)
        total = own.count()
        avg_score = db.session.query(db.func.avg(Resume.resume_score)) \
            .filter(Resume.user_id == current_user.id).scalar() or 0
        avg_ats = db.session.query(db.func.avg(Resume.ats_score)) \
            .filter(Resume.user_id == current_user.id).scalar() or 0
        
        # Get top skills across this user's own resumes
        all_skills = {}
        for resume in own.all():
            skills = json.loads(resume.skill_categories) if resume.skill_categories else []
            for skill in skills:
                all_skills[skill] = all_skills.get(skill, 0) + 1
        
        top_skills = sorted(all_skills.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return jsonify({
            'total_analyses': total,
            'avg_resume_score': round(avg_score, 1),
            'avg_ats_score': round(avg_ats, 1),
            'top_skills': [{'skill': k, 'count': v} for k, v in top_skills]
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@api_bp.route('/download-pdf/<int:resume_id>', methods=['GET'])
@login_required
def api_download_pdf(resume_id):
    """API endpoint to download original resume file - owner only"""
    try:
        resume = Resume.query.get_or_404(resume_id)
        if resume.user_id != current_user.id:
            return jsonify({'success': False, 'error': 'You do not have access to this resume'}), 403
        
        storage = get_storage()
        if not storage.exists(resume.file_path):
            return jsonify({'success': False, 'error': 'File not found'}), 404

        resolved = storage.resolve(resume.file_path)
        if resolved['type'] == 'local_path':
            return send_file(
                resolved['value'],
                as_attachment=True,
                download_name=resume.original_filename
            )
        # Remote backend (e.g. S3/Cloudinary) resolved to a signed URL
        return redirect(resolved['value'])
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ======================== CHAT ROUTES ========================

@main_bp.route('/chat')
@login_required
def chat_page():
    """Chat page for resume assistance"""
    return render_template('chat.html')


# -------------------- Chat Sessions --------------------

@api_bp.route('/chat/sessions', methods=['GET'])
@login_required
def api_list_sessions():
    """List the current user's chat sessions, newest first"""
    try:
        sessions = ChatSession.query.filter_by(user_id=current_user.id) \
            .order_by(ChatSession.updated_at.desc()).all()
        return jsonify({
            'success': True,
            'sessions': [s.to_dict() for s in sessions]
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/chat/sessions', methods=['POST'])
@login_required
def api_create_session():
    """Create a new chat session for the current user"""
    try:
        session_obj = ChatSession(user_id=current_user.id)
        db.session.add(session_obj)
        db.session.commit()
        return jsonify({'success': True, 'session': session_obj.to_dict()}), 201
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/chat/sessions/<int:session_id>', methods=['DELETE'])
@login_required
def api_delete_session(session_id):
    """Delete a chat session - owner only"""
    try:
        session_obj = ChatSession.query.get_or_404(session_id)
        if session_obj.user_id != current_user.id:
            return jsonify({'success': False, 'error': 'Access denied'}), 403
        db.session.delete(session_obj)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Session deleted'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/chat/sessions/<int:session_id>/messages', methods=['GET'])
@login_required
def api_get_session_messages(session_id):
    """Get all messages for a chat session - owner only"""
    try:
        session_obj = ChatSession.query.get_or_404(session_id)
        if session_obj.user_id != current_user.id:
            return jsonify({'success': False, 'error': 'Access denied'}), 403
        messages = ChatMessage.query.filter_by(session_id=session_id) \
            .order_by(ChatMessage.created_at).all()
        return jsonify({
            'success': True,
            'messages': [m.to_dict() for m in messages]
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# -------------------- Chat Messages --------------------

@api_bp.route('/chat/message', methods=['POST'])
@login_required
def api_chat_message():
    """API endpoint for chat messages"""
    try:
        from app.chatbot import chat

        data = request.get_json()
        message = data.get('message', '').strip()
        session_id = data.get('session_id')

        if not message:
            return jsonify({'success': False, 'error': 'Message cannot be empty'}), 400

        if not session_id:
            return jsonify({'success': False, 'error': 'No session specified'}), 400

        # Verify the session belongs to this user
        session_obj = ChatSession.query.get(session_id)
        if not session_obj or session_obj.user_id != current_user.id:
            return jsonify({'success': False, 'error': 'Session not found'}), 404

        # Process message with chatbot
        response = chat(message, session_id)

        return jsonify(response)

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/chat/score-resume', methods=['POST'])
@login_required
def api_score_resume():
    """API endpoint to score a resume using chatbot"""
    try:
        from app.chatbot import score_resume

        data = request.get_json()
        resume_text = data.get('resume_text', '').strip()

        if not resume_text:
            return jsonify({'success': False, 'error': 'Resume text cannot be empty'}), 400

        result = score_resume(resume_text)
        return jsonify(result)

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
