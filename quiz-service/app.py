"""
QUIZ SERVICE  —  port 5002
Handles: buat ujian, tambah soal, bagikan link
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
import os, requests, jwt, random, string, logging, time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# ── Database configuration with env-var validation ───────────────────
_DB_VARS = {
    'DB_HOST':     os.getenv('DB_HOST'),
    'DB_USER':     os.getenv('DB_USER'),
    'DB_PASSWORD': os.getenv('DB_PASSWORD'),
    'DB_NAME':     os.getenv('DB_NAME'),
}
_missing = [k for k, v in _DB_VARS.items() if not v]
if _missing:
    logger.warning(
        "Missing database environment variable(s): %s. "
        "Falling back to localhost defaults — set DB_HOST, DB_USER, "
        "DB_PASSWORD, and DB_NAME for a production database.",
        ', '.join(_missing)
    )

DB_URI = (
    f"mysql+pymysql://{os.getenv('DB_USER','root')}:{os.getenv('DB_PASSWORD','rootpassword')}"
    f"@{os.getenv('DB_HOST','localhost')}/{os.getenv('DB_NAME','quizapp')}"
)
app.config['SQLALCHEMY_DATABASE_URI'] = DB_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
JWT_SECRET     = os.getenv('JWT_SECRET', 'dev-secret')
AUTH_SERVICE   = os.getenv('AUTH_SERVICE_URL', 'http://localhost:5001')

db = SQLAlchemy(app)

# ── Models ───────────────────────────────────────────────────────────
class Exam(db.Model):
    __tablename__ = 'exams'
    id            = db.Column(db.Integer, primary_key=True)
    judul         = db.Column(db.String(200), nullable=False)
    deskripsi     = db.Column(db.Text)
    guru_id       = db.Column(db.Integer, nullable=False)
    kode_link     = db.Column(db.String(20), unique=True, nullable=False)
    durasi_menit  = db.Column(db.Integer, default=60)
    aktif         = db.Column(db.Boolean, default=True)
    questions     = db.relationship('Question', backref='exam', lazy=True)

class Question(db.Model):
    __tablename__ = 'questions'
    id            = db.Column(db.Integer, primary_key=True)
    exam_id       = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    nomor         = db.Column(db.Integer, nullable=False)
    teks_soal     = db.Column(db.Text, nullable=False)
    opsi_a        = db.Column(db.String(500), nullable=False)
    opsi_b        = db.Column(db.String(500), nullable=False)
    opsi_c        = db.Column(db.String(500), nullable=False)
    opsi_d        = db.Column(db.String(500), nullable=False)
    kunci_jawaban = db.Column(db.String(1), nullable=False)

# ── Helper ───────────────────────────────────────────────────────────
def get_current_user(req):
    token = req.headers.get('Authorization', '').replace('Bearer ', '')
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
    except Exception:
        return None

def kode_unik():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

# ── Routes ───────────────────────────────────────────────────────────
@app.route('/quiz/buat', methods=['POST'])
def buat_ujian():
    user = get_current_user(request)
    if not user or user['role'] != 'guru':
        return jsonify({'error': 'Hanya guru yang bisa membuat ujian'}), 403

    data = request.json
    exam = Exam(
        judul        = data['judul'],
        deskripsi    = data.get('deskripsi', ''),
        guru_id      = user['user_id'],
        kode_link    = kode_unik(),
        durasi_menit = data.get('durasi_menit', 60)
    )
    db.session.add(exam)
    db.session.flush()   # dapatkan ID sebelum commit

    # Tambah soal sekaligus
    for i, soal in enumerate(data.get('soal', []), start=1):
        q = Question(
            exam_id       = exam.id,
            nomor         = i,
            teks_soal     = soal['teks_soal'],
            opsi_a        = soal['opsi_a'],
            opsi_b        = soal['opsi_b'],
            opsi_c        = soal['opsi_c'],
            opsi_d        = soal['opsi_d'],
            kunci_jawaban = soal['kunci_jawaban'].upper()
        )
        db.session.add(q)

    db.session.commit()
    return jsonify({
        'message':    'Ujian berhasil dibuat',
        'exam_id':    exam.id,
        'kode_link':  exam.kode_link,
        'jumlah_soal': len(data.get('soal', []))
    }), 201


@app.route('/quiz/<kode_link>', methods=['GET'])
def ambil_ujian(kode_link):
    """Siswa membuka ujian via kode link. Kunci jawaban TIDAK dikirim."""
    user = get_current_user(request)
    if not user:
        return jsonify({'error': 'Token diperlukan'}), 401

    exam = Exam.query.filter_by(kode_link=kode_link, aktif=True).first()
    if not exam:
        return jsonify({'error': 'Ujian tidak ditemukan atau sudah tidak aktif'}), 404

    soal_list = []
    for q in sorted(exam.questions, key=lambda x: x.nomor):
        soal_list.append({
            'id':       q.id,
            'nomor':    q.nomor,
            'teks_soal': q.teks_soal,
            'opsi_a':   q.opsi_a,
            'opsi_b':   q.opsi_b,
            'opsi_c':   q.opsi_c,
            'opsi_d':   q.opsi_d,
            # kunci_jawaban sengaja tidak dikirim ke siswa
        })

    return jsonify({
        'exam_id':      exam.id,
        'judul':        exam.judul,
        'deskripsi':    exam.deskripsi,
        'durasi_menit': exam.durasi_menit,
        'soal':         soal_list
    })


@app.route('/quiz/<int:exam_id>/kunci', methods=['GET'])
def ambil_kunci(exam_id):
    """Hanya dipanggil oleh submission-service (internal)."""
    exam = Exam.query.get_or_404(exam_id)
    kunci = {q.id: q.kunci_jawaban for q in exam.questions}
    return jsonify({'kunci': kunci, 'total_soal': len(exam.questions)})


@app.route('/quiz/guru/ujian-saya', methods=['GET'])
def ujian_saya():
    user = get_current_user(request)
    if not user or user['role'] != 'guru':
        return jsonify({'error': 'Hanya guru'}), 403

    exams = Exam.query.filter_by(guru_id=user['user_id']).all()
    return jsonify([{
        'id':           e.id,
        'judul':        e.judul,
        'kode_link':    e.kode_link,
        'jumlah_soal':  len(e.questions),
        'durasi_menit': e.durasi_menit,
        'aktif':        e.aktif
    } for e in exams])


@app.route('/health')
def health():
    return jsonify({'service': 'quiz', 'status': 'ok'})


def _wait_for_db(retries=10, delay=3):
    """Probe the database connection before the app starts serving traffic.

    Retries up to *retries* times with *delay* seconds between attempts so
    that a briefly-unavailable database (e.g. container still booting) does
    not cause a permanent crash.  Returns True when the connection succeeds,
    False if all attempts are exhausted.
    """
    from sqlalchemy import text
    for attempt in range(1, retries + 1):
        try:
            with app.app_context():
                db.session.execute(text('SELECT 1'))
            logger.info("Database connection established.")
            return True
        except Exception as exc:
            logger.warning(
                "Database not ready (attempt %d/%d): %s — retrying in %ds…",
                attempt, retries, exc, delay
            )
            time.sleep(delay)
    logger.error(
        "Could not connect to the database after %d attempts. "
        "Check DB_HOST, DB_USER, DB_PASSWORD, and DB_NAME.",
        retries
    )
    return False


if __name__ == '__main__':
    _wait_for_db()
    with app.app_context():
        try:
            db.create_all()
            logger.info("Database tables created / verified.")
        except Exception as exc:
            logger.error(
                "db.create_all() failed — the app will start but database "
                "operations may not work until the connection is restored: %s",
                exc
            )
    app.run(host='0.0.0.0', port=5002, debug=True)
