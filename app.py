"""Aplikasi utama SIPABAMA-SUMUT."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from database import get_database_url, get_engine, list_public_tables, get_table_columns, load_public_table, run_readonly_query
from dashboard import ALIASES, guess_column, prepare_data, render_dashboard

st.set_page_config(
    page_title="SIPABAMA-SUMUT | Dashboard Produksi Padi",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
[data-testid="stSidebar"] {background:#F0F5FA;border-right:1px solid #E1EAF2}
[data-testid="stSidebar"] h2 {color:#203047}
div.stButton>button {border-radius:10px;font-weight:650}
</style>
""", unsafe_allow_html=True)

st.sidebar.markdown("# 🌾 SIPABAMA-SUMUT")
st.sidebar.caption("Sistem Informasi Produksi Padi Sumatera Utara")
st.sidebar.markdown("---")

mode = st.sidebar.radio("Pilih sumber data", ["Database Neon", "Upload CSV", "Data contoh"], index=0)
raw_df = None
source_label = ""
data_note = ""

if mode == "Database Neon":
    database_url = get_database_url()
    if not database_url:
        st.title("🌾 SIPABAMA-SUMUT")
        st.info("Koneksi Neon belum diatur. Masukkan NEON_DATABASE_URL pada Streamlit Secrets untuk membaca data asli. Untuk mencoba tampilan, pilih 'Data contoh' pada sidebar.")
        st.markdown("**Format Secrets:**")
        st.code('NEON_DATABASE_URL = "postgresql://USER:PASSWORD@HOST/DB?sslmode=require"', language="toml")
        st.stop()
    try:
        engine = get_engine(database_url)
        tables = list_public_tables(engine)
        if not tables:
            st.error("Tidak ditemukan tabel atau view pada schema public di database Neon.")
            st.stop()
        st.sidebar.success("Terhubung ke Neon")
        read_method = st.sidebar.radio("Cara mengambil data", ["Pilih tabel", "Query SQL khusus"], help="Pilih tabel jika kabupaten, kecamatan, dan produksi sudah berada dalam satu tabel/view. Pilih Query SQL jika data tersebar di beberapa tabel.")

        if read_method == "Pilih tabel":
            with st.sidebar.form("table_form"):
                selected_table = st.selectbox("Pilih tabel / view", tables)
                load_clicked = st.form_submit_button("Muat data dari Neon", type="primary", use_container_width=True)
            if load_clicked or st.session_state.get("loaded_table") == selected_table:
                try:
                    if load_clicked or "loaded_raw_df" not in st.session_state:
                        with st.spinner("Membaca data dari Neon..."):
                            st.session_state["loaded_raw_df"] = load_public_table(engine, selected_table)
                            st.session_state["loaded_table"] = selected_table
                    raw_df = st.session_state["loaded_raw_df"].copy()
                    source_label = f"Neon Database · public.{selected_table}"
                    data_note = "Data dibaca langsung dari tabel/view Neon. Maksimum 250.000 baris per pemuatan."
                except Exception as exc:
                    st.error(f"Gagal membaca tabel: {exc}")
                    st.stop()
            else:
                st.title("🌾 SIPABAMA-SUMUT")
                st.info("Pilih tabel atau view yang berisi data kabupaten, kecamatan, dan produksi, lalu klik **Muat data dari Neon**.")
                st.stop()
        else:
            with st.sidebar.expander("Lihat struktur tabel Neon"):
                for table_name in tables:
                    try:
                        cols = get_table_columns(engine, table_name)
                        st.caption(f"public.{table_name}")
                        st.code(", ".join(cols), language="text")
                    except Exception:
                        st.caption(f"public.{table_name}: kolom tidak dapat dibaca")
            st.title("🌾 SIPABAMA-SUMUT")
            st.info("Gunakan satu query SELECT untuk menggabungkan tabel kabupaten, kecamatan, dan produksi. Hasil query harus memiliki kolom kabupaten, kecamatan, produksi, dan opsional tahun.")
            sql_text = st.text_area(
                "Query SQL (SELECT saja)",
                height=190,
                placeholder="SELECT k.nama_kabupaten AS kabupaten,\n       kc.nama_kecamatan AS kecamatan,\n       p.produksi AS produksi_ton,\n       p.tahun\nFROM ...",
                help="Lihat struktur tabel pada sidebar. Query hanya boleh SELECT atau WITH dan satu pernyataan."
            )
            run_sql = st.button("Jalankan query Neon", type="primary")
            if run_sql:
                try:
                    with st.spinner("Menjalankan query baca-saja..."):
                        st.session_state["neon_sql_df"] = run_readonly_query(engine, sql_text)
                        st.session_state["neon_sql_text"] = sql_text
                except Exception as exc:
                    st.error(f"Query belum berhasil dijalankan: {exc}")
            if st.session_state.get("neon_sql_text") == sql_text and "neon_sql_df" in st.session_state:
                raw_df = st.session_state["neon_sql_df"].copy()
                source_label = "Neon Database · Query SQL khusus"
                data_note = "Hasil query baca-saja dari Neon. Maksimum 250.000 baris ditampilkan."
            else:
                st.stop()
    except Exception as exc:
        st.error("Koneksi ke Neon gagal. Periksa kembali Secrets dan izin database.")
        with st.expander("Detail teknis error"):
            st.code(str(exc))
        st.stop()

elif mode == "Upload CSV":
    st.title("🌾 SIPABAMA-SUMUT")
    st.info("Unggah CSV hasil ekspor dari Neon atau file data produksi padi.")
    uploaded = st.file_uploader("Pilih file CSV", type=["csv"])
    if uploaded is not None:
        try:
            raw_df = pd.read_csv(uploaded)
            source_label = f"File CSV · {uploaded.name}"
            data_note = "Data berasal dari CSV yang diunggah pengguna."
        except Exception as exc:
            st.error(f"File CSV tidak dapat dibaca: {exc}")
            st.stop()
    else:
        st.stop()

else:
    sample_path = "sample_data.csv"
    try:
        raw_df = pd.read_csv(sample_path)
    except Exception:
        st.error("sample_data.csv tidak ditemukan. Pastikan file ini ikut diunggah ke GitHub.")
        st.stop()
    source_label = "DATA CONTOH / SIMULASI"
    data_note = "Data contoh hanya untuk menguji tampilan, bukan statistik resmi Sumatera Utara."
    st.warning("Mode DEMO: data yang ditampilkan merupakan data simulasi, bukan data asli atau statistik resmi.")

if raw_df is None or raw_df.empty:
    st.warning("Data kosong. Pilih sumber data lain atau periksa isi tabel.")
    st.stop()

st.sidebar.markdown("---")
st.sidebar.markdown("### Pemetaan kolom")
columns = raw_df.columns.tolist()

def mapping_widget(label: str, target: str, required: bool = True):
    guess = guess_column(columns, target)
    options = ["— Tidak digunakan —"] + columns
    default = (options.index(guess) if guess in options else 0) if not required else (options.index(guess) if guess in options else 0)
    selected = st.sidebar.selectbox(label, options, index=default, key=f"map_{target}")
    if selected == "— Tidak digunakan —":
        return None
    return selected

kab_col = mapping_widget("Kolom kabupaten", "kabupaten")
kec_col = mapping_widget("Kolom kecamatan", "kecamatan")
prod_col = mapping_widget("Kolom jumlah produksi", "produksi")
year_col = mapping_widget("Kolom tahun (opsional)", "tahun", required=False)
unit = st.sidebar.selectbox("Satuan produksi pada data sumber", ["Ton", "Kilogram (kg)", "Kuintal"], index=0)

mapping = {"kabupaten": kab_col, "kecamatan": kec_col, "produksi": prod_col, "tahun": year_col}
try:
    data, quality = prepare_data(raw_df, mapping, unit)
except Exception as exc:
    st.error(f"Data belum dapat dianalisis: {exc}")
    st.info("Pilih kembali pemetaan kolom di sidebar. Minimal harus ada kolom kabupaten, kecamatan, dan produksi.")
    with st.expander("Lihat nama kolom yang tersedia"):
        st.write(columns)
    st.stop()

if quality["baris_dibuang"]:
    st.sidebar.warning(f"{quality['baris_dibuang']} baris tidak valid/tidak lengkap tidak disertakan dalam analisis.")

render_dashboard(data, source_label=source_label, data_note=data_note)
