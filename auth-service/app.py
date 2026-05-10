"""
AUTH SERVICE  —  port 5001
Handles: register, login, token verify
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
import jwt, bcrypt, os
from datetime import datetime, timedelta

app = Flask(__name__)
CORS(app)

DB_URI = (
    f"mysql+pymysql://{os.getenv('DB_USER','root')}:{os.getenv('DB_PASSWORD','rootpassword')}"
    f"@{os.getenv('DB_HOST','localhost')}/{os.getenv('DB_NAME','quizapp')}"
)
app.config['SQLALCHEMY_DATABASE_URI'] = DB_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
JWT_SECRET = os.getenv('JWT_SECRET', 'dev-secret')

db = SQLAlchemy(app)

# ── Model ────────────────────────────────────────────────────────────
class User(db.Model):
    __tablename__ = 'users'
    id       = db.Column(db.Integer, primary_key=True)
    nama     = db.Column(db.String(100), nullable=False)
    email    = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role     = db.Column(db.Enum('guru', 'siswa'), nullable=False)

# ── Helper ───────────────────────────────────────────────────────────
def buat_token(user):
    payload = {
        'user_id': user.id,
        'role':    user.role,
        'nama':    user.nama,
        'exp':     datetime.utcnow() + timedelta(hours=8)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm='HS256')

# ── Routes ───────────────────────────────────────────────────────────
@app.route('/auth/register', methods=['POST'])
def register():
    data = request.json
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email sudah terdaftar'}), 400

    hashed = bcrypt.hashpw(data['password'].encode(), bcrypt.gensalt()).decode()
    user = User(nama=data['nama'], email=data['email'], password=hashed, role=data['role'])
    db.session.add(user)
    db.session.commit()
    return jsonify({'message': 'Registrasi berhasil', 'user_id': user.id}), 201


@app.route('/auth/login', methods=['POST'])
def login():
    data = request.json
    user = User.query.filter_by(email=data['email']).first()
    if not user or not bcrypt.checkpw(data['password'].encode(), user.password.encode()):
        return jsonify({'error': 'Email atau password salah'}), 401

    token = buat_token(user)
    return jsonify({'token': token, 'role': user.role, 'nama': user.nama}), 200


@app.route('/auth/verify', methods=['POST'])
def verify():
    """Dipanggil oleh service lain untuk validasi token."""
    token = request.json.get('token')
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        return jsonify({'valid': True, 'user': payload}), 200
    except jwt.ExpiredSignatureError:
        return jsonify({'valid': False, 'error': 'Token expired'}), 401
    except jwt.InvalidTokenError:
        return jsonify({'valid': False, 'error': 'Token tidak valid'}), 401


@app.route('/health')
def health():
    return jsonify({'service': 'auth', 'status': 'ok'})


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5001, debug=True)
