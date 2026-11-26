"""Visualisasi dan analisis produksi padi SIPABAMA-SUMUT."""
from __future__ import annotations

import re
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PALETTE = ["#1769AA", "#69B8F2", "#F05D5E", "#FFA6A6", "#20A895", "#F3B647", "#8067C7", "#7A9E45", "#E58A35", "#56748D"]
INK = "#203047"
MUTED = "#718096"

ALIASES = {
    "kabupaten": ["kabupaten", "nama_kabupaten", "kab_kota", "kabupaten_kota", "kabkota", "kab_kota_name"],
    "kecamatan": ["kecamatan", "nama_kecamatan", "kec", "subdistrict", "district_sub"],
    "produksi": ["produksi_ton", "produksi", "jumlah_produksi", "produksi_padi", "total_produksi", "hasil_produksi", "production", "production_ton", "tonase"],
    "tahun": ["tahun", "year", "tahun_data", "periode", "period"],
}


def normalize_name(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value).strip().lower()).strip("_")


def guess_column(columns: list[str], target: str) -> str | None:
    normalized = {normalize_name(c): c for c in columns}
    for alias in ALIASES[target]:
        if alias in normalized:
            return normalized[alias]
    # Fallback parsial untuk variasi nama kolom.
    for normalized_name, original in normalized.items():
        if target == "kabupaten" and "kabupaten" in normalized_name:
            return original
        if target == "kecamatan" and "kecamatan" in normalized_name:
            return original
        if target == "produksi" and ("produksi" in normalized_name or "production" in normalized_name):
            return original
        if target == "tahun" and ("tahun" in normalized_name or "year" in normalized_name):
            return original
    return None


def parse_number(value):
    """Baca angka dengan format umum Indonesia maupun internasional."""
    if pd.isna(value):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(" ", "")
    if not text:
        return None
    if "," in text and "." in text:
        # Pemisah terakhir dianggap desimal: 1.234,56 atau 1,234.56
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        parts = text.split(",")
        text = text.replace(",", ".") if len(parts[-1]) <= 2 else text.replace(",", "")
    elif text.count(".") > 1:
        parts = text.split(".")
        text = "".join(parts[:-1]) + ("." + parts[-1] if len(parts[-1]) <= 2 else parts[-1])
    try:
        return float(text)
    except ValueError:
        return None


def prepare_data(raw: pd.DataFrame, mapping: dict[str, str | None], unit: str) -> tuple[pd.DataFrame, dict]:
    required = ["kabupaten", "kecamatan", "produksi"]
    missing = [key for key in required if not mapping.get(key)]
    if missing:
        raise ValueError("Pilih kolom untuk: " + ", ".join(missing))

    data = pd.DataFrame()
    data["kabupaten"] = raw[mapping["kabupaten"]].astype("string").str.strip()
    data["kecamatan"] = raw[mapping["kecamatan"]].astype("string").str.strip()
    data["produksi_asli"] = raw[mapping["produksi"]].map(parse_number)
    if mapping.get("tahun"):
        data["tahun"] = raw[mapping["tahun"]].astype("string").str.strip()
    else:
        data["tahun"] = "Tidak tersedia"

    factor = {"Ton": 1.0, "Kilogram (kg)": 0.001, "Kuintal": 0.1}.get(unit, 1.0)
    data["produksi_ton"] = data["produksi_asli"] * factor
    before = len(data)
    data = data.dropna(subset=["kabupaten", "kecamatan", "produksi_ton"])
    data = data[(data["kabupaten"] != "") & (data["kecamatan"] != "") & (data["produksi_ton"] >= 0)]
    removed = before - len(data)
    return data, {"baris_awal": before, "baris_valid": len(data), "baris_dibuang": removed, "unit_asli": unit}


def fmt(value: float, decimals: int = 2) -> str:
    return f"{value:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def apply_theme():
    st.markdown("""
    <style>
    .stApp {background:#F4F7FB;color:#203047}
    .block-container {max-width:1500px;padding-top:1.35rem;padding-bottom:2.5rem}
    [data-testid="stHeader"] {background:rgba(244,247,251,.92)}
    .hero {background:linear-gradient(115deg,#123B65 0%,#1769AA 55%,#20A895 100%);padding:28px 30px;border-radius:22px;color:#fff;margin-bottom:20px;box-shadow:0 12px 30px rgba(23,105,170,.16)}
    .hero h1 {color:#fff;font-weight:800;font-size:2.05rem;margin:0 0 5px 0;letter-spacing:-.03em}
    .hero p {color:rgba(255,255,255,.9);margin:0;font-size:1rem}
    .eyebrow {text-transform:uppercase;font-size:.72rem;letter-spacing:.12em;font-weight:700;color:#CDEAF4;margin-bottom:9px}
    [data-testid="stMetric"] {background:#fff;border:1px solid #E5ECF4;border-radius:16px;padding:14px 17px;box-shadow:0 5px 18px rgba(32,48,71,.035)}
    [data-testid="stMetricLabel"] {color:#718096}
    [data-testid="stMetricValue"] {color:#203047;font-weight:750}
    .section-sub {color:#718096;font-size:.9rem;margin-top:-9px;margin-bottom:12px}
    .insight {background:#fff;border:1px solid #E5ECF4;border-left:5px solid #20A895;border-radius:14px;padding:16px 18px;margin:5px 0 12px 0;line-height:1.65}
    .soft-card {background:#fff;border:1px solid #E5ECF4;border-radius:16px;padding:16px 18px}
    .tag {display:inline-block;padding:4px 10px;border-radius:100px;background:#E6F6F3;color:#147A70;font-size:.76rem;font-weight:700}
    div[data-testid="stPlotlyChart"] {background:#fff;border:1px solid #E5ECF4;border-radius:16px;padding:8px;box-shadow:0 5px 18px rgba(32,48,71,.035)}
    </style>
    """, unsafe_allow_html=True)


def chart_layout(fig: go.Figure, height: int = 390):
    fig.update_layout(height=height, margin=dict(l=18, r=24, t=55, b=28), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter,Arial,sans-serif", color=INK, size=12), title=dict(x=.02, xanchor="left", font=dict(size=16)), legend_title_text="")
    fig.update_xaxes(showgrid=True, gridcolor="#EAF0F6", zeroline=False)
    fig.update_yaxes(showgrid=False, zeroline=False)
    return fig


def render_dashboard(data: pd.DataFrame, source_label: str, data_note: str = ""):
    apply_theme()
    if data.empty:
        st.warning("Belum ada baris data yang dapat dianalisis.")
        return

    st.markdown(f"""
    <div class="hero">
      <div class="eyebrow">Sistem Informasi Produksi Padi Sumatera Utara</div>
      <h1>🌾 SIPABAMA-SUMUT</h1>
      <p>Dashboard analisis produksi padi · Perbandingan kabupaten dan kecamatan</p>
    </div>
    """, unsafe_allow_html=True)

    st.sidebar.markdown("## 🎛️ Filter analisis")
    filtered = data.copy()
    if "tahun" in filtered.columns:
        years = sorted([str(y) for y in filtered["tahun"].dropna().unique() if str(y) != "Tidak tersedia"])
        if years:
            year_choice = st.sidebar.selectbox("Periode / tahun", ["Semua tahun"] + years)
            if year_choice != "Semua tahun":
                filtered = filtered[filtered["tahun"].astype(str) == year_choice]
    districts = sorted(filtered["kabupaten"].dropna().unique().tolist())
    district_choice = st.sidebar.multiselect("Kabupaten/kota", districts, default=districts)
    filtered = filtered[filtered["kabupaten"].isin(district_choice)]
    subdistricts = sorted(filtered["kecamatan"].dropna().unique().tolist())
    sub_choice = st.sidebar.multiselect("Kecamatan (opsional)", subdistricts, default=subdistricts)
    filtered = filtered[filtered["kecamatan"].isin(sub_choice)]
    st.sidebar.markdown("---")
    st.sidebar.caption("Sumber: " + source_label)
    if data_note:
        st.sidebar.caption(data_note)

    if filtered.empty:
        st.warning("Tidak ada data untuk kombinasi filter ini. Ubah pilihan filter di sisi kiri.")
        return

    by_kab = filtered.groupby("kabupaten", as_index=False)["produksi_ton"].sum().sort_values("produksi_ton", ascending=False)
    by_kec = filtered.groupby(["kabupaten", "kecamatan"], as_index=False)["produksi_ton"].sum().sort_values("produksi_ton", ascending=False)
    total = float(filtered["produksi_ton"].sum())
    n_kab = int(filtered["kabupaten"].nunique())
    n_kec = int(filtered[["kabupaten", "kecamatan"]].drop_duplicates().shape[0])
    avg = total / n_kec if n_kec else 0
    top_kab = by_kab.iloc[0]
    low_kab = by_kab.iloc[-1]
    top_kec = by_kec.iloc[0]
    share_top3 = float(by_kab.head(3)["produksi_ton"].sum() / total * 100) if total else 0
    median = float(by_kab["produksi_ton"].median())

    st.markdown("### Ringkasan produksi")
    st.markdown('<div class="section-sub">Indikator utama mengikuti filter tahun dan wilayah yang dipilih.</div>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total produksi", f"{fmt(total)} ton")
    c2.metric("Kabupaten/kota", f"{n_kab}")
    c3.metric("Kecamatan", f"{n_kec}")
    c4.metric("Rata-rata per kecamatan", f"{fmt(avg)} ton")

    tab1, tab2, tab3 = st.tabs(["📊 Ikhtisar wilayah", "🔎 Analisis & tabel", "🧾 Data yang digunakan"])
    with tab1:
        st.markdown("### Analisis perbandingan wilayah")
        st.markdown('<div class="section-sub">Kontribusi dan peringkat produksi pada wilayah yang dipilih.</div>', unsafe_allow_html=True)
        left, right = st.columns([.95, 1.25], gap="large")
        with left:
            pie_data = by_kab.copy()
            if len(pie_data) > 7:
                other = float(pie_data.iloc[6:]["produksi_ton"].sum())
                pie_data = pd.concat([pie_data.head(6), pd.DataFrame([{"kabupaten": "Kabupaten lainnya", "produksi_ton": other}])], ignore_index=True)
            fig = px.pie(pie_data, names="kabupaten", values="produksi_ton", hole=.58, color_discrete_sequence=PALETTE)
            fig.update_traces(textposition="inside", texttemplate="%{percent:.1%}", marker=dict(line=dict(color="white", width=3)), hovertemplate="<b>%{label}</b><br>%{value:,.2f} ton<extra></extra>")
            fig.update_layout(title="Proporsi produksi menurut kabupaten", showlegend=True, legend=dict(orientation="v", y=.5, x=1.02), margin=dict(l=8,r=105,t=55,b=15))
            st.plotly_chart(chart_layout(fig, 400), use_container_width=True, config={"displayModeBar": False})
        with right:
            bars = by_kab.sort_values("produksi_ton", ascending=True)
            fig = px.bar(bars, x="produksi_ton", y="kabupaten", orientation="h", color="kabupaten", text="produksi_ton", color_discrete_sequence=PALETTE)
            fig.update_traces(texttemplate="%{text:,.2f}", textposition="outside", cliponaxis=False, hovertemplate="<b>%{y}</b><br>%{x:,.2f} ton<extra></extra>")
            fig.update_layout(title="Produksi menurut kabupaten/kota", showlegend=False, xaxis_title="Produksi (ton)", yaxis_title="")
            st.plotly_chart(chart_layout(fig, max(400, 230 + len(bars)*35)), use_container_width=True, config={"displayModeBar": False})

        st.markdown("### Produksi menurut kecamatan")
        top10 = by_kec.head(10).copy()
        top10["label"] = top10["kecamatan"] + " · " + top10["kabupaten"]
        top10 = top10.sort_values("produksi_ton", ascending=True)
        fig = px.bar(top10, x="produksi_ton", y="label", orientation="h", color="kabupaten", text="produksi_ton", color_discrete_sequence=PALETTE)
        fig.update_traces(texttemplate="%{text:,.2f}", textposition="outside", cliponaxis=False, hovertemplate="<b>%{y}</b><br>%{x:,.2f} ton<extra></extra>")
        fig.update_layout(title="10 kecamatan dengan produksi tertinggi", xaxis_title="Produksi (ton)", yaxis_title="")
        st.plotly_chart(chart_layout(fig, 440), use_container_width=True, config={"displayModeBar": False})

        if filtered["tahun"].nunique() > 1 and "Tidak tersedia" not in filtered["tahun"].astype(str).unique().tolist():
            trend = filtered.groupby("tahun", as_index=False)["produksi_ton"].sum()
            trend["tahun_sort"] = pd.to_numeric(trend["tahun"], errors="coerce")
            trend = trend.sort_values("tahun_sort")
            fig = px.line(trend, x="tahun", y="produksi_ton", markers=True, title="Perkembangan produksi menurut tahun")
            fig.update_traces(line=dict(color="#1769AA", width=3), marker=dict(size=8))
            fig.update_layout(xaxis_title="Tahun", yaxis_title="Produksi (ton)")
            st.plotly_chart(chart_layout(fig, 330), use_container_width=True, config={"displayModeBar": False})

    with tab2:
        st.markdown("### Interpretasi hasil analisis wilayah")
        gap = float(by_kab.iloc[0]["produksi_ton"] - by_kab.iloc[1]["produksi_ton"]) if len(by_kab) > 1 else 0
        insights = [
            f"Kabupaten dengan produksi tertinggi adalah **{top_kab['kabupaten']}**, sebesar **{fmt(float(top_kab['produksi_ton']))} ton** atau **{float(top_kab['produksi_ton'])/total*100:.1f}%** dari total produksi terpilih.",
            f"Kabupaten dengan produksi terendah adalah **{low_kab['kabupaten']}**, sebesar **{fmt(float(low_kab['produksi_ton']))} ton**.",
            f"Kecamatan dengan produksi tertinggi adalah **{top_kec['kecamatan']} ({top_kec['kabupaten']})**, sebesar **{fmt(float(top_kec['produksi_ton']))} ton**.",
            f"Tiga kabupaten teratas menyumbang **{share_top3:.1f}%** dari total produksi. Angka ini menunjukkan tingkat konsentrasi produksi pada wilayah teratas.",
            f"Selisih produksi kabupaten peringkat pertama dan kedua adalah **{fmt(gap)} ton**. Median produksi kabupaten adalah **{fmt(median)} ton**.",
        ]
        for idx, insight_text in enumerate(insights, start=1):
            with st.container(border=True):
                st.markdown(f"**Temuan {idx}.** {insight_text}")
        st.caption("Interpretasi bersifat deskriptif berdasarkan data dan filter yang dipilih; tidak menyimpulkan penyebab perbedaan produksi.")

        st.markdown("### Tabel peringkat kabupaten/kota")
        kab_table = by_kab.copy()
        kab_table.insert(0, "Peringkat", range(1, len(kab_table)+1))
        kab_table["Kontribusi (%)"] = kab_table["produksi_ton"] / total * 100 if total else 0
        kab_table = kab_table.rename(columns={"kabupaten":"Kabupaten/Kota", "produksi_ton":"Produksi (ton)"})
        st.dataframe(kab_table.round({"Produksi (ton)":2,"Kontribusi (%)":2}), use_container_width=True, hide_index=True)

        st.markdown("### Tabel peringkat kecamatan")
        kec_table = by_kec.copy()
        kec_table.insert(0, "Peringkat", range(1, len(kec_table)+1))
        kec_table = kec_table.rename(columns={"kabupaten":"Kabupaten/Kota", "kecamatan":"Kecamatan", "produksi_ton":"Produksi (ton)"})
        st.dataframe(kec_table.round({"Produksi (ton)":2}), use_container_width=True, hide_index=True)

    with tab3:
        st.markdown("### Data setelah filter")
        st.write(f"Jumlah baris: **{len(filtered):,}** · Satuan: **ton**")
        display = filtered[["tahun", "kabupaten", "kecamatan", "produksi_ton"]].copy()
        display = display.rename(columns={"tahun":"Tahun", "kabupaten":"Kabupaten/Kota", "kecamatan":"Kecamatan", "produksi_ton":"Produksi (ton)"})
        st.dataframe(display, use_container_width=True, hide_index=True)
        csv = display.to_csv(index=False).encode("utf-8-sig")
        st.download_button("⬇️ Unduh data hasil filter (CSV)", data=csv, file_name="sipabama_data_terfilter.csv", mime="text/csv")
        st.markdown("### Pemeriksaan kualitas data")
        st.metric("Baris yang dianalisis", f"{len(filtered):,}")
        st.caption("Periksa data sumber untuk memastikan tidak ada duplikasi, perbedaan satuan, atau pencatatan ganda sebelum menarik kesimpulan.")

    st.markdown("---")
    st.caption(f"Sumber data: {source_label} · Seluruh hasil mengikuti filter yang dipilih · Angka produksi ditampilkan dalam ton.")
