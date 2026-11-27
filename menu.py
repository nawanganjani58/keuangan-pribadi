from datetime import date

import mysql.connector
import pandas as pd
import streamlit as st

KATEGORI = {
    "Pemasukan": ["Gaji", "Uang Saku", "Bonus", "Hadiah", "Lainnya"],
    "Pengeluaran": [
        "Makan & Minum",
        "Transportasi",
        "Belanja",
        "Pendidikan",
        "Hiburan",
        "Tagihan",
        "Lainnya",
    ],
}


def rupiah(angka):
    return "Rp {:,.0f}".format(float(angka)).replace(",", ".")


# ---------------------------------------------------
# DASHBOARD
# ---------------------------------------------------
def tampilkan_dashboard(get_connection):
    st.title("📊 Dashboard")
    st.write(f"Halo, **{st.session_state.nama}**! Catat keuanganmu dengan rapi di sini.")

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT jenis, SUM(nominal) FROM transaksi "
            "WHERE user_id = %s GROUP BY jenis",
            (st.session_state.user_id,),
        )
        total = {jenis: float(jumlah) for jenis, jumlah in cur.fetchall()}
    finally:
        cur.close()
        conn.close()

    masuk = total.get("Pemasukan", 0)
    keluar = total.get("Pengeluaran", 0)

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Pemasukan", rupiah(masuk))
    c2.metric("Total Pengeluaran", rupiah(keluar))
    c3.metric("Saldo", rupiah(masuk - keluar))


# ---------------------------------------------------
# TAMBAH / INPUT + SIMPAN DATA (INSERT)
# ---------------------------------------------------
def tampilkan_input(get_connection):
    st.title("➕ Tambah Transaksi")

    # jenis di luar form supaya daftar kategori ikut berubah
    jenis = st.selectbox("Jenis transaksi", ["Pemasukan", "Pengeluaran"])

    with st.form("form_transaksi", clear_on_submit=True):
        tanggal = st.date_input("Tanggal", value=date.today())
        kategori = st.selectbox("Kategori", KATEGORI[jenis])
        keterangan = st.text_input("Keterangan")
        nominal = st.number_input("Nominal (Rp)", min_value=0, step=1000, value=0)
        simpan = st.form_submit_button("Simpan")

    if simpan:
        if nominal <= 0:
            st.warning("Nominal harus lebih dari 0.")
            return
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO transaksi (user_id, tanggal, jenis, kategori, keterangan, nominal) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    st.session_state.user_id,
                    tanggal,
                    jenis,
                    kategori,
                    keterangan,
                    nominal,
                ),
            )
            conn.commit()
            cur.close()
            conn.close()
            st.success("Transaksi berhasil disimpan!")
        except mysql.connector.Error as e:
            st.error(f"Gagal menyimpan data: {e}")


# ---------------------------------------------------
# LIHAT DATA (SELECT)
# ---------------------------------------------------
def tampilkan_data(get_connection):
    st.title("📋 Data Transaksi")

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT id_transaksi, tanggal, jenis, kategori, keterangan, nominal "
            "FROM transaksi WHERE user_id = %s ORDER BY tanggal DESC, id_transaksi DESC",
            (st.session_state.user_id,),
        )
        baris = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    if not baris:
        st.info("Belum ada transaksi. Tambahkan lewat menu Tambah Transaksi.")
        return

    df = pd.DataFrame(
        baris,
        columns=["ID", "Tanggal", "Jenis", "Kategori", "Keterangan", "Nominal"],
    )
    df["Nominal"] = df["Nominal"].astype(float)
    st.dataframe(df, use_container_width=True, hide_index=True)


# ---------------------------------------------------
# MENU UTAMA (dipanggil dari login.py)
# ---------------------------------------------------
def jalankan_menu(get_connection):
    st.sidebar.title("💰 Keuangan Pribadi")
    st.sidebar.write(f"Login sebagai: **{st.session_state.nama}**")

    pilihan = st.sidebar.radio(
        "Menu", ["Dashboard", "Tambah Transaksi", "Lihat Data", "Logout"]
    )

    try:
        if pilihan == "Dashboard":
            tampilkan_dashboard(get_connection)
        elif pilihan == "Tambah Transaksi":
            tampilkan_input(get_connection)
        elif pilihan == "Lihat Data":
            tampilkan_data(get_connection)
        elif pilihan == "Logout":
            st.session_state.logged_in = False
            st.session_state.user_id = None
            st.session_state.nama = ""
            st.rerun()
    except mysql.connector.Error as e:
        st.error(f"Terjadi kesalahan database: {e}")