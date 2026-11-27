import hashlib
import os

import mysql.connector
import streamlit as st

import menu  # file menu.py (satu folder dengan login.py)

st.set_page_config(page_title="Keuangan Pribadi", page_icon="💰")


# ---------------------------------------------------
# 1. KONEKSI DATABASE (ke TiDB Cloud, diatur di database.py)
# ---------------------------------------------------
from databasee import koneksi as get_connection


# ---------------------------------------------------
# 2. HASH PASSWORD (pakai pustaka bawaan Python)
# ---------------------------------------------------
def hash_password(password):
    salt = os.urandom(16)
    hasil = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return salt.hex() + "$" + hasil.hex()


def cek_password(password, tersimpan):
    try:
        salt_hex, hash_hex = tersimpan.split("$")
    except ValueError:
        return False
    hasil = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt_hex), 100_000
    )
    return hasil.hex() == hash_hex


# ---------------------------------------------------
# 3. FUNGSI REGISTER DAN LOGIN
# ---------------------------------------------------
def register_user(nama, username, password):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cur.fetchone():
            return False, "Username sudah dipakai, coba yang lain."
        cur.execute(
            "INSERT INTO users (nama, username, password) VALUES (%s, %s, %s)",
            (nama, username, hash_password(password)),
        )
        conn.commit()
        return True, "Register berhasil! Silakan login."
    finally:
        cur.close()
        conn.close()


def login_user(username, password):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT id, nama, password FROM users WHERE username = %s", (username,)
        )
        row = cur.fetchone()
        if row and cek_password(password, row[2]):
            return {"id": row[0], "nama": row[1]}
        return None
    finally:
        cur.close()
        conn.close()


# ---------------------------------------------------
# 4. SESSION STATE
# ---------------------------------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.nama = ""


# ---------------------------------------------------
# 5. TAMPILAN HALAMAN
# ---------------------------------------------------
if st.session_state.logged_in:
    # Sudah login -> tampilkan menu utama (dari menu.py)
    menu.jalankan_menu(get_connection)
else:
    st.title("💰 Aplikasi Keuangan Pribadi")
    pilihan = st.radio("Pilih", ["Login", "Register"], horizontal=True)

    if pilihan == "Login":
        st.subheader("Login")
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")

        if st.button("Login"):
            if not username or not password:
                st.warning("Username dan password wajib diisi.")
            else:
                try:
                    user = login_user(username, password)
                except mysql.connector.Error as e:
                    st.error(f"Gagal terhubung ke database: {e}")
                    user = None
                if user:
                    st.session_state.logged_in = True
                    st.session_state.user_id = user["id"]
                    st.session_state.nama = user["nama"]
                    st.rerun()
                else:
                    st.error("Login gagal: username atau password salah.")

    else:
        st.subheader("Register")
        nama = st.text_input("Nama lengkap", key="reg_nama")
        username = st.text_input("Username", key="reg_username")
        password = st.text_input("Password", type="password", key="reg_password")

        if st.button("Daftar"):
            if not nama or not username or not password:
                st.warning("Semua kolom wajib diisi.")
            else:
                try:
                    ok, pesan = register_user(nama, username, password)
                    if ok:
                        st.success(pesan)
                    else:
                        st.error(pesan)
                except mysql.connector.Error as e:
                    st.error(f"Gagal terhubung ke database: {e}")