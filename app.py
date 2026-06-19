import os
import uuid
import logging
import json
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
from flask_session import Session
from dotenv import load_dotenv
import pandas as pd
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from io import BytesIO

# Import Modules
from modules.file_handler import process_file
from modules.analyzer import perform_analysis
from modules.visualizer import generate_charts
from modules.llm_summarizer import generate_summary

load_dotenv()

# App Configuration
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev_secret_key_12345")
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = int(os.getenv("MAX_UPLOAD_MB", 50)) * 1024 * 1024
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_PERMANENT'] = False

# Database Config
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Ensure Folders Exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(app.root_path, 'static', 'charts'), exist_ok=True)

# Initialize Extensions
db = SQLAlchemy(app)
Session(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# User Model
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    name = db.Column(db.String(100), nullable=True)
    email = db.Column(db.String(120), unique=True, nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    gender = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text, nullable=True)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Create DB
with app.app_context():
    db.create_all()

# Logging Setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Allowed Extensions
ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def landing():
    return render_template('landing.html')

@app.route('/dashboard')
@login_required
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        gender = request.form.get('gender')
        address = request.form.get('address')
        
        if User.query.filter_by(username=username).first():
            flash("Username already exists.")
            return redirect(url_for('register'))
        if email and User.query.filter_by(email=email).first():
            flash("Email already exists.")
            return redirect(url_for('register'))
        
        new_user = User(
            username=username, 
            password_hash=generate_password_hash(password),
            name=name,
            email=email,
            phone=phone,
            gender=gender,
            address=address
        )
        db.session.add(new_user)
        db.session.commit()
        flash("Registration successful. Please log in.")
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('index'))
        flash("Invalid username or password.")
        
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/upload', methods=['POST'])
@login_required
def upload_file():
    if 'file' not in request.files:
        flash("No file part provided.")
        return redirect(request.url)
    
    file = request.files['file']
    if file.filename == '':
        flash("No file selected.")
        return redirect(request.url)
    
    if file and allowed_file(file.filename):
        filename = f"{uuid.uuid4()}_{file.filename}"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        custom_prompt = request.form.get('custom_prompt', '')
        
        try:
            start_time = datetime.now()
            
            # Step 1: File Handling
            metadata = process_file(file_path, file.filename)
            
            # Step 2: Analysis
            analysis = perform_analysis(metadata)
            
            # Step 3: Visualization
            chart_paths = generate_charts(metadata, os.path.join(app.root_path, 'static', 'charts'))
            
            # Step 4: AI Summary
            ai_summary = generate_summary(metadata, analysis, user_prompt=custom_prompt)
            
            # Record Processing Time
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Results to store in session (drop dataframe to save space)
            session['results'] = {
                "metadata": {k: v for k, v in metadata.items() if k != 'dataframe'},
                "analysis": analysis,
                "charts": chart_paths,
                "ai_summary": ai_summary,
                "processing_time": f"{processing_time:.2f}s"
            }
            
            # Cleanup
            if os.path.exists(file_path):
                os.remove(file_path)
                
            return redirect(url_for('results'))
            
        except Exception as e:
            logger.error(f"Error during upload processing: {str(e)}")
            if os.path.exists(file_path):
                os.remove(file_path)
            flash(f"Error: {str(e)}")
            return redirect(url_for('index'))
    else:
        flash("Invalid file format. Allowed: CSV, XLSX, XLS.")
        return redirect(request.url)

@app.route('/results')
@login_required
def results():
    results_data = session.get('results')
    if not results_data:
        flash("No analysis results found. Please upload a file.")
        return redirect(url_for('index'))
    
    return render_template('results.html', **results_data)

@app.route('/download-report')
@login_required
def download_report():
    results_data = session.get('results')
    if not results_data:
        flash("No analysis data available.")
        return redirect(url_for('index'))

    # Create PDF Report
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Title
    p.setFont("Helvetica-Bold", 13)
    p.drawString(50, height - 50, f"An Intelligent Data Sense-Making System - {results_data['metadata']['filename']}")
    
    # AI Summary
    p.setFont("Helvetica-Bold", 12)
    p.drawString(100, height - 80, "AI Executive Summary")
    p.setFont("Helvetica", 10)
    summary = results_data['ai_summary'].get('executive_summary', 'N/A')
    # Text wrapping logic simplified
    text_object = p.beginText(100, height - 100)
    for line in [summary[i:i+80] for i in range(0, len(summary), 80)]:
        text_object.textLine(line)
    p.drawText(text_object)
    
    # Key Insights
    curr_y = height - 200
    p.setFont("Helvetica-Bold", 12)
    p.drawString(100, curr_y, "Key Insights")
    curr_y -= 20
    p.setFont("Helvetica", 10)
    for insight in results_data['ai_summary'].get('key_insights', [])[:5]:
        p.drawString(110, curr_y, f"• {insight[:80]}")
        curr_y -= 15
    
    # Basic Stats
    curr_y -= 30
    p.setFont("Helvetica-Bold", 12)
    p.drawString(100, curr_y, "Dataset Overview")
    curr_y -= 20
    p.setFont("Helvetica", 10)
    p.drawString(110, curr_y, f"Total Rows: {results_data['metadata']['total_rows']}")
    p.drawString(110, curr_y - 15, f"Total Columns: {results_data['metadata']['columns']}")
    p.drawString(110, curr_y - 30, f"Processing Time: {results_data['processing_time']}")
    
    # Add Visualizations
    charts = results_data.get('charts', [])
    if charts:
        p.showPage()
        p.setFont("Helvetica-Bold", 14)
        p.drawString(50, height - 50, "Visualizations")
        
        curr_y = height - 100
        for i, chart_path in enumerate(charts[:4]): # limit to 4 charts
            full_path = os.path.join(app.root_path, 'static', chart_path)
            if os.path.exists(full_path):
                if i > 0 and i % 2 == 0:
                    p.showPage()
                    curr_y = height - 100
                    
                p.drawImage(full_path, 100, curr_y - 250, width=400, height=250, preserveAspectRatio=True)
                curr_y -= 280
                
    p.showPage()
    p.save()
    buffer.seek(0)
    
    return send_file(
        buffer, 
        as_attachment=True, 
        download_name=f"Data_Sense_Report_{results_data['metadata']['filename']}.pdf", 
        mimetype='application/pdf'
    )

@app.errorhandler(413)
def request_entity_too_large(error):
    flash("File is too large! Maximum limit is 50MB.")
    return redirect(url_for('index')), 413

@app.errorhandler(500)
def internal_server_error(error):
    logger.error(f"Internal Error: {str(error)}")
    return "The server encountered an error and could not complete your request.", 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
