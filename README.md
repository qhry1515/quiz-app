# QuizApp — Sistem Penilaian Otomatis (Microservice)

Aplikasi ujian online berbasis microservice dengan 4 service terpisah.

## Arsitektur

```
Frontend (Nginx :80)
       │
       ├── /auth/       →  Auth Service     (Flask :5001)
       ├── /quiz/       →  Quiz Service     (Flask :5002)
       ├── /submit      →  Submission Svc   (Flask :5003)
       ├── /hasil/      →  Submission Svc   (Flask :5003)
       └── /analytics/  →  Analytics Svc   (Flask :5004)
                                    │
                              MySQL Database (:3306)
```

## Cara Menjalankan (Docker — Paling Mudah)

### Prasyarat
- Install Docker Desktop: https://www.docker.com/products/docker-desktop/
- Install Docker Compose (sudah termasuk di Docker Desktop)

### Langkah

```bash
# 1. Clone / download project ini
cd quiz-app

# 2. Jalankan semua service sekaligus
docker-compose up --build

# 3. Buka browser
http://localhost
```

Selesai! Semua service berjalan otomatis.

---

## Cara Menjalankan Tanpa Docker (Manual)

Cocok kalau tidak mau hosting, cukup untuk demo lokal.

### Prasyarat
- Python 3.10+
- MySQL sudah terinstall dan berjalan

### Setup Database

```sql
-- Di MySQL, jalankan file init.sql
mysql -u root -p < init.sql
```

### Jalankan tiap service di terminal terpisah

**Terminal 1 — Auth Service:**
```bash
cd auth-service
pip install -r requirements.txt
set DB_HOST=localhost
set DB_USER=root
set DB_PASSWORD=passwordmu
set JWT_SECRET=rahasia123
python app.py
# Berjalan di http://localhost:5001
```

**Terminal 2 — Quiz Service:**
```bash
cd quiz-service
pip install -r requirements.txt
set AUTH_SERVICE_URL=http://localhost:5001
python app.py
# Berjalan di http://localhost:5002
```

**Terminal 3 — Submission Service:**
```bash
cd submission-service
pip install -r requirements.txt
set QUIZ_SERVICE_URL=http://localhost:5002
python app.py
# Berjalan di http://localhost:5003
```

**Terminal 4 — Analytics Service:**
```bash
cd analytics-service
pip install -r requirements.txt
set SUBMISSION_SERVICE_URL=http://localhost:5003
python app.py
# Berjalan di http://localhost:5004
```

**Terminal 5 — Frontend:**
```bash
cd frontend
# Buka index.html di browser, atau pakai Live Server di VS Code
# Ubah API URL di index.html bagian CONFIG:
const API = {
  auth:       'http://localhost:5001',
  quiz:       'http://localhost:5002',
  submit:     'http://localhost:5003/submit',
  hasil:      'http://localhost:5003/hasil',
  analytics:  'http://localhost:5004',
};
```

---

## Hosting (Opsional)

Kalau mau di-hosting, opsi paling murah/gratis:

| Platform | Cocok untuk | Gratis? |
|---|---|---|
| **Railway** | Docker Compose langsung upload | ✅ Trial ada |
| **Render** | Deploy tiap service terpisah | ✅ Free tier |
| **VPS Niagahoster** | Full kontrol, murah ~50rb/bln | 💰 Bayar |
| **Localhost + ngrok** | Demo sementara tanpa hosting | ✅ Gratis |

### Paling Cepat: Ngrok (untuk demo/presentasi)
```bash
# Install ngrok: https://ngrok.com/download
# Jalankan semua service manual dulu, lalu:
ngrok http 80
# Dapat URL public sementara, bagikan ke dosen
```

---

## Struktur File

```
quiz-app/
├── docker-compose.yml       ← Orchestrator semua service
├── init.sql                 ← Schema database
├── auth-service/
│   ├── app.py               ← Register, Login, Verify token
│   ├── Dockerfile
│   └── requirements.txt
├── quiz-service/
│   ├── app.py               ← Buat ujian, kelola soal
│   ├── Dockerfile
│   └── requirements.txt
├── submission-service/
│   ├── app.py               ← Submit jawaban, koreksi otomatis
│   ├── Dockerfile
│   └── requirements.txt
├── analytics-service/
│   ├── app.py               ← Statistik kelas, top 3, rata-rata
│   ├── Dockerfile
│   └── requirements.txt
└── frontend/
    ├── Dockerfile
    ├── nginx.conf            ← Proxy ke semua service
    └── templates/
        └── index.html        ← UI guru & siswa (SPA)
```

## API Endpoints

### Auth Service (:5001)
| Method | Endpoint | Deskripsi |
|---|---|---|
| POST | /auth/register | Daftar akun baru |
| POST | /auth/login | Login, dapat token |
| POST | /auth/verify | Verifikasi token (internal) |

### Quiz Service (:5002)
| Method | Endpoint | Deskripsi |
|---|---|---|
| POST | /quiz/buat | Guru buat ujian + soal |
| GET | /quiz/{kode} | Siswa buka ujian via kode |
| GET | /quiz/guru/ujian-saya | Daftar ujian milik guru |

### Submission Service (:5003)
| Method | Endpoint | Deskripsi |
|---|---|---|
| POST | /submit | Siswa kumpulkan jawaban |
| GET | /hasil/siswa/{exam_id} | Siswa lihat nilai |
| GET | /hasil/guru/{exam_id} | Internal: semua submission |

### Analytics Service (:5004)
| Method | Endpoint | Deskripsi |
|---|---|---|
| GET | /analytics/kelas/{exam_id} | Statistik lengkap kelas |
