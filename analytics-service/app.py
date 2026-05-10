"""
ANALYTICS SERVICE  —  port 5004
Handles: statistik kelas, nilai tertinggi, rata-rata
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
import os, jwt, requests

app = Flask(__name__)
CORS(app)

JWT_SECRET         = os.getenv('JWT_SECRET', 'dev-secret')
SUBMISSION_SERVICE = os.getenv('SUBMISSION_SERVICE_URL', 'http://submission-service:5003')
AUTH_SERVICE       = os.getenv('AUTH_SERVICE_URL', 'http://auth-service:5001')

# ── Helper ───────────────────────────────────────────────────────────
def get_current_user(req):
    token = req.headers.get('Authorization', '').replace('Bearer ', '')
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
    except Exception:
        return None

# ── Routes ───────────────────────────────────────────────────────────
@app.route('/analytics/kelas/<int:exam_id>', methods=['GET'])
def statistik_kelas(exam_id):
    user = get_current_user(request)
    if not user or user['role'] != 'guru':
        return jsonify({'error': 'Hanya guru yang bisa melihat statistik kelas'}), 403

    # Ambil semua submission dari submission-service
    resp = requests.get(f"{SUBMISSION_SERVICE}/hasil/guru/{exam_id}")
    if resp.status_code != 200:
        return jsonify({'error': 'Gagal mengambil data submission'}), 500

    submissions = resp.json()
    if not submissions:
        return jsonify({'message': 'Belum ada siswa yang mengerjakan'}), 200

    nilai_list = [s['nilai'] for s in submissions]

    # ── Hitung statistik ─────────────────────────────────────────────
    rata_rata   = round(sum(nilai_list) / len(nilai_list), 1)
    nilai_max   = max(nilai_list)
    nilai_min   = min(nilai_list)
    jumlah_lulus = sum(1 for n in nilai_list if n >= 70)  # KKM 70

    # Top 3 nilai tertinggi
    sorted_subs = sorted(submissions, key=lambda x: x['nilai'], reverse=True)
    top_3 = sorted_subs[:3]

    # Distribusi nilai (A/B/C/D/E)
    def grade(n):
        if n >= 90: return 'A'
        if n >= 80: return 'B'
        if n >= 70: return 'C'
        if n >= 60: return 'D'
        return 'E'

    distribusi = {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'E': 0}
    for n in nilai_list:
        distribusi[grade(n)] += 1

    return jsonify({
        'total_siswa':   len(submissions),
        'rata_rata':     rata_rata,
        'nilai_tertinggi': nilai_max,
        'nilai_terendah':  nilai_min,
        'jumlah_lulus':  jumlah_lulus,
        'jumlah_tidak_lulus': len(submissions) - jumlah_lulus,
        'top_3': top_3,
        'distribusi_nilai': distribusi,
        'semua_nilai': sorted(
            [{'siswa_id': s['siswa_id'], 'nilai': s['nilai'],
              'benar': s['jumlah_benar'], 'salah': s['jumlah_salah']} for s in submissions],
            key=lambda x: x['nilai'], reverse=True
        )
    })


@app.route('/health')
def health():
    return jsonify({'service': 'analytics', 'status': 'ok'})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5004, debug=True)
