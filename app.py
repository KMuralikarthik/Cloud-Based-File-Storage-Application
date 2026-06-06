import os
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory, abort
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from models import db, User, FileMetadata
from storage import storage

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    if current_user.is_authenticated:
        files = FileMetadata.query.filter_by(user_id=current_user.id).order_by(FileMetadata.upload_timestamp.desc()).all()
        return render_template('index.html', files=files, storage=storage)
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Login Unsuccessful. Please check email and password', 'danger')
    return render_template('auth.html', action='Login')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        user_exists = User.query.filter_by(email=email).first()
        if user_exists:
            flash('Email address already exists', 'danger')
            return redirect(url_for('register'))
            
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, email=email, password_hash=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        flash('Account created successfully! You can now log in.', 'success')
        return redirect(url_for('login'))
    return render_template('auth.html', action='Register')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/upload', methods=['POST'])
@login_required
def upload_file():
    if 'file' not in request.files:
        flash('No file part', 'danger')
        return redirect(url_for('index'))
    file = request.files['file']
    if file.filename == '':
        flash('No selected file', 'danger')
        return redirect(url_for('index'))
    if file:
        original_filename = file.filename
        content_type = file.content_type
        # Save to storage (S3 or local mock)
        try:
            storage_key = storage.save_file(file)
            
            # File obj stream is exhausted or advanced, let's get size before saving? Or use seek(0,2) to get size.
            file.seek(0, 2)
            file_size = file.tell()
            
            # Save metadata to DB
            new_file = FileMetadata(
                user_id=current_user.id,
                original_filename=original_filename,
                storage_key=storage_key,
                file_size=file_size,
                content_type=content_type
            )
            db.session.add(new_file)
            db.session.commit()
            flash('File uploaded successfully', 'success')
        except Exception as e:
            flash(f'Error uploading file: {str(e)}', 'danger')
            
    return redirect(url_for('index'))

@app.route('/download/<storage_key>')
@login_required
def download_file(storage_key):
    """Fallback route for downloading files when using local storage mock."""
    file_meta = FileMetadata.query.filter_by(storage_key=storage_key, user_id=current_user.id).first()
    if not file_meta:
        abort(404)
        
    if storage.storage_type == 's3':
        # If it's S3, the user should be hitting the presigned URL instead, but just in case:
        url = storage.get_file_url(storage_key, file_meta.original_filename)
        return redirect(url)
    
    return send_from_directory(
        storage.local_path, 
        storage_key, 
        as_attachment=True, 
        download_name=file_meta.original_filename
    )

@app.route('/delete/<int:file_id>', methods=['POST'])
@login_required
def delete_file(file_id):
    file_meta = FileMetadata.query.get_or_404(file_id)
    if file_meta.user_id != current_user.id:
        abort(403)
        
    try:
        storage.delete_file(file_meta.storage_key)
        db.session.delete(file_meta)
        db.session.commit()
        flash('File deleted successfully', 'success')
    except Exception as e:
        flash(f'Error deleting file: {str(e)}', 'danger')
        
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)
