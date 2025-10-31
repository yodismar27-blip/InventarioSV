import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_session import Session
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__, static_folder='src', template_folder='src')

# --- Configuración General ---
app.config["SECRET_KEY"] = 'dev-secret-key-for-flask-session'

# --- Configuración de Sesión del Lado del Servidor ---
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
if not os.path.exists('flask_session'):
    os.makedirs('flask_session')
app.config["SESSION_FILE_DIR"] = "flask_session"

# --- Configuración de la Base de Datos ---
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# --- Inicialización de Extensiones ---
Session(app)
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# --- Modelos de la Base de Datos ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fullname = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(50), nullable=False)
    location = db.Column(db.String(100))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# --- Creación del Primer Usuario (si no existe) ---
with app.app_context():
    db.create_all()
    if not User.query.filter_by(email='admin@example.com').first():
        print("Creando usuario admin por defecto...")
        admin_user = User(fullname="Admin User", email='admin@example.com', role='Admin', location='Principal')
        admin_user.set_password('password')
        db.session.add(admin_user)
        db.session.commit()

# --- Rutas Principales ---
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # El formulario de login pide 'technician_id', que usamos como email
        email = request.form.get('technician_id')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            session['user_id'] = user.id
            session['user_fullname'] = user.fullname
            flash(f'Bienvenido de nuevo, {user.fullname}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('ID de Técnico o contraseña incorrectos.', 'error')
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash('Por favor, inicie sesión para acceder.', 'error')
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Has cerrado la sesión exitosamente.', 'info')
    return redirect(url_for('home'))

# --- Rutas de Gestión de Usuarios ---
@app.route('/users')
def users():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    all_users = User.query.all()
    return render_template('users.html', users=all_users)

@app.route('/add_user', methods=['GET', 'POST'])
def add_user():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        fullname = request.form.get('fullname')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        location = request.form.get('location')

        if User.query.filter_by(email=email).first():
            flash('El email ya está registrado.', 'error')
            return render_template('add_user.html', form_data=request.form)

        new_user = User(fullname=fullname, email=email, role=role, location=location)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        
        flash(f'Usuario {fullname} creado exitosamente.', 'success')
        return redirect(url_for('users'))
        
    return render_template('add_user.html')

@app.route('/edit_user/<int:user_id>', methods=['GET', 'POST'])
def edit_user(user_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_to_edit = User.query.get_or_404(user_id)

    if request.method == 'POST':
        user_to_edit.fullname = request.form.get('fullname')
        user_to_edit.email = request.form.get('email')
        user_to_edit.role = request.form.get('role')
        user_to_edit.location = request.form.get('location')
        
        new_password = request.form.get('password')
        if new_password:
            user_to_edit.set_password(new_password)
            
        db.session.commit()
        flash(f'Usuario {user_to_edit.fullname} actualizado exitosamente.', 'success')
        return redirect(url_for('users'))

    return render_template('edit_user.html', user=user_to_edit)

@app.route('/delete_user/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if user_id == session.get('user_id'):
        flash('No puedes eliminar tu propia cuenta.', 'error')
        return redirect(url_for('users'))

    user_to_delete = User.query.get_or_404(user_id)
    db.session.delete(user_to_delete)
    db.session.commit()
    flash(f'Usuario {user_to_delete.fullname} eliminado exitosamente.', 'success')
    return redirect(url_for('users'))

# --- Otras Rutas ---
@app.route('/warehouses')
def warehouses():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('warehouses.html')

@app.route('/transfers')
def transfers():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('transfers.html')

if __name__ == '__main__':
    app.run(debug=True)