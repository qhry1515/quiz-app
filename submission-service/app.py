"""
SUBMISSION SERVICE  —  port 5003
Handles: siswa submit jawaban, koreksi otomatis
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
import os, jwt, requests

app = Flask(__name__)
CORS(app)

DB_URI = (
    f"mysql+pymysql://{os.getenv('DB_USER','root')}:{os.getenv('DB_PASSWORD','rootpassword')}"
    f"@{os.getenv('DB_HOST','localhost')}/{os.getenv('DB_NAME','quizapp')}"
)
app.config['SQLALCHEMY_DATABASE_URI'] = DB_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
JWT_SECRET   = os.getenv('JWT_SECRET', 'dev-secret')
QUIZ_SERVICE = os.getenv('QUIZ_SERVICE_URL', 'http://localhost:5002')

db = SQLAlchemy(app)

# ── Models ───────────────────────────────────────────────────────────
class Submission(db.Model):
    __tablename__ = 'submissions'
    id            = db.Column(db.Integer, primary_key=True)
    exam_id       = db.Column(db.Integer, nullable=False)
    siswa_id      = db.Column(db.Integer, nullable=False)
    nilai         = db.Column(db.Float)
    jumlah_benar  = db.Column(db.Integer, default=0)
    jumlah_salah  = db.Column(db.Integer, default=0)
    answers       = db.relationship('Answer', backref='submission', lazy=True)

class Answer(db.Model):
    __tablename__ = 'answers'
    id            = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.Integer, db.ForeignKey('submissions.id'), nullable=False)
    question_id   = db.Column(db.Integer, nullable=False)
    jawaban_siswa = db.Column(db.String(1))
    is_benar      = db.Column(db.Boolean)

# ── Helper ───────────────────────────────────────────────────────────
def get_current_user(req):
    token = req.headers.get('Authorization', '').replace('Bearer ', '')
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
    except Exception:
        return None

# ── Routes ───────────────────────────────────────────────────────────
@app.route('/submit', methods=['POST'])
def submit_jawaban():
    user = get_current_user(request)
    if not user or user['role'] != 'siswa':
        return jsonify({'error': 'Hanya siswa yang bisa submit'}), 403

    data    = request.json
    exam_id = data['exam_id']

    # Cek sudah pernah submit?
    existing = Submission.query.filter_by(exam_id=exam_id, siswa_id=user['user_id']).first()
    if existing:
        return jsonify({'error': 'Kamu sudah mengerjakan ujian ini'}), 400

    # Ambil kunci jawaban dari quiz-service (internal call)
    resp = requests.get(f"{QUIZ_SERVICE}/quiz/{exam_id}/kunci")
    if resp.status_code != 200:
        return jsonify({'error': 'Gagal mengambil kunci jawaban'}), 500

    kunci_data  = resp.json()
    kunci       = kunci_data['kunci']        # {question_id: 'A'/'B'/'C'/'D'}
    total_soal  = kunci_data['total_soal']

    # Hitung nilai
    jawaban_siswa = data['jawaban']          # [{question_id: X, jawaban: 'A'}, ...]
    benar = 0
    detail_answers = []

    for j in jawaban_siswa:
        qid         = str(j['question_id'])
        jwb         = j.get('jawaban', '').upper()
        is_benar    = (kunci.get(qid) == jwb)
        if is_benar:
            benar += 1
        detail_answers.append({'question_id': j['question_id'], 'jawaban': jwb, 'is_benar': is_benar})

    salah = total_soal - benar
    nilai = round((benar / total_soal) * 100, 1) if total_soal > 0 else 0

    # Simpan ke DB
    sub = Submission(
        exam_id      = exam_id,
        siswa_id     = user['user_id'],
        nilai        = nilai,
        jumlah_benar = benar,
        jumlah_salah = salah
    )
    db.session.add(sub)
    db.session.flush()

    for d in detail_answers:
        ans = Answer(
            submission_id = sub.id,
            question_id   = d['question_id'],
            jawaban_siswa = d['jawaban'],
            is_benar      = d['is_benar']
        )
        db.session.add(ans)

    db.session.commit()

    return jsonify({
        'message':      'Ujian berhasil dikumpulkan',
        'nilai':        nilai,
        'jumlah_benar': benar,
        'jumlah_salah': salah,
        'total_soal':   total_soal
    }), 201


@app.route('/hasil/siswa/<int:exam_id>', methods=['GET'])
def hasil_siswa(exam_id):
    """Siswa melihat nilai akhirnya."""
    user = get_current_user(request)
    if not user:
        return jsonify({'error': 'Token diperlukan'}), 401

    sub = Submission.query.filter_by(exam_id=exam_id, siswa_id=user['user_id']).first()
    if not sub:
        return jsonify({'error': 'Belum ada submission untuk ujian ini'}), 404

    return jsonify({
        'nilai':        sub.nilai,
        'jumlah_benar': sub.jumlah_benar,
        'jumlah_salah': sub.jumlah_salah
    })


@app.route('/hasil/guru/<int:exam_id>', methods=['GET'])
def hasil_guru(exam_id):
    """Internal: dipakai analytics-service untuk ambil semua submission."""
    subs = Submission.query.filter_by(exam_id=exam_id).all()
    return jsonify([{
        'siswa_id':     s.siswa_id,
        'nilai':        s.nilai,
        'jumlah_benar': s.jumlah_benar,
        'jumlah_salah': s.jumlah_salah
    } for s in subs])


@app.route('/health')
def health():
    return jsonify({'service': 'submission', 'status': 'ok'})


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5003, debug=True)
