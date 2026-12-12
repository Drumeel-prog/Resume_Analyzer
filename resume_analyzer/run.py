import os
from app import create_app, db

# Get Flask environment (development or production)
flask_env = os.environ.get('FLASK_ENV', 'development')
app = create_app(flask_env)

@app.shell_context_processor
def make_shell_context():
    """Make shell context for Flask CLI"""
    return {'db': db}

@app.teardown_appcontext
def shutdown_session(exception=None):
    """Cleanup after request"""
    db.session.remove()

if __name__ == '__main__':
    # Debug mode only in development
    debug_mode = flask_env == 'development'
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=debug_mode, host='0.0.0.0', port=port)

#  if not active: \.venv\Scripts\Activate.ps1