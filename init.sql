-- ============================================================
--  QuizApp - Database Schema
-- ============================================================

CREATE DATABASE IF NOT EXISTS quizapp;
USE quizapp;

-- Users (guru & siswa)
CREATE TABLE IF NOT EXISTS users (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    nama        VARCHAR(100) NOT NULL,
    email       VARCHAR(100) UNIQUE NOT NULL,
    password    VARCHAR(255) NOT NULL,
    role        ENUM('guru', 'siswa') NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Kelas / Ujian yang dibuat guru
CREATE TABLE IF NOT EXISTS exams (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    judul       VARCHAR(200) NOT NULL,
    deskripsi   TEXT,
    guru_id     INT NOT NULL,
    kode_link   VARCHAR(20) UNIQUE NOT NULL,   -- kode unik untuk dibagikan ke siswa
    durasi_menit INT DEFAULT 60,
    aktif       BOOLEAN DEFAULT TRUE,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (guru_id) REFERENCES users(id)
);

-- Soal-soal dalam ujian
CREATE TABLE IF NOT EXISTS questions (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    exam_id     INT NOT NULL,
    nomor       INT NOT NULL,
    teks_soal   TEXT NOT NULL,
    opsi_a      VARCHAR(500) NOT NULL,
    opsi_b      VARCHAR(500) NOT NULL,
    opsi_c      VARCHAR(500) NOT NULL,
    opsi_d      VARCHAR(500) NOT NULL,
    kunci_jawaban CHAR(1) NOT NULL,            -- A/B/C/D
    FOREIGN KEY (exam_id) REFERENCES exams(id) ON DELETE CASCADE
);

-- Submission / pengerjaan siswa
CREATE TABLE IF NOT EXISTS submissions (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    exam_id     INT NOT NULL,
    siswa_id    INT NOT NULL,
    nilai       FLOAT,
    jumlah_benar INT DEFAULT 0,
    jumlah_salah INT DEFAULT 0,
    selesai_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unik_submission (exam_id, siswa_id),
    FOREIGN KEY (exam_id)  REFERENCES exams(id),
    FOREIGN KEY (siswa_id) REFERENCES users(id)
);

-- Jawaban detail per soal
CREATE TABLE IF NOT EXISTS answers (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    submission_id INT NOT NULL,
    question_id   INT NOT NULL,
    jawaban_siswa CHAR(1),                     -- A/B/C/D
    is_benar      BOOLEAN,
    FOREIGN KEY (submission_id) REFERENCES submissions(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id)   REFERENCES questions(id)
);
