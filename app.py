import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dataclasses import dataclass

# ─── KONFIGURASI HALAMAN ──────────────────────────────────────────────────────
st.set_page_config(
    page_title="Modul Simulasi - Antrean Ujian",
    page_icon="📝",
    layout="wide",
)

# ─── CUSTOM CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-title { font-size: 2.2rem; font-weight: 700; color: #1E3A8A; text-align: center; }
    .sub-title { font-size: 1.1rem; color: #475569; text-align: center; margin-bottom: 1.5rem; }
    .metric-card {
        background: linear-gradient(135deg, #1E3A8A, #2563EB);
        border-radius: 12px; padding: 15px; color: white; text-align: center;
    }
    .metric-value { font-size: 1.7rem; font-weight: 700; }
    .section-header {
        background: #EFF6FF; border-left: 5px solid #2563EB;
        padding: 8px 15px; font-weight: 600; color: #1E3A8A; margin: 15px 0;
    }
</style>
""", unsafe_allow_html=True)

# ─── LOGIKA SIMULASI ──────────────────────────────────────────────────────────
@dataclass
class QueueConfig:
    n_mahasiswa: int
    rata_kedatangan: float
    rata_pelayanan: float
    seed: int

def jalankan_simulasi(config: QueueConfig):
    # Memastikan seed adalah integer
    np.random.seed(int(config.seed))
    
    # Generate data menggunakan distribusi eksponensial
    inter_arrival = np.random.exponential(config.rata_kedatangan, config.n_mahasiswa)
    durasi_layan = np.random.exponential(config.rata_pelayanan, config.n_mahasiswa)
    
    waktu_datang = np.cumsum(inter_arrival)
    mulai_layan = np.zeros(config.n_mahasiswa)
    selesai_layan = np.zeros(config.n_mahasiswa)
    waktu_tunggu = np.zeros(config.n_mahasiswa)
    waktu_sistem = np.zeros(config.n_mahasiswa)

    for i in range(config.n_mahasiswa):
        if i == 0:
            mulai_layan[i] = waktu_datang[i]
        else:
            # Logika Antrean: Datang vs Selesai Orang Sebelumnya
            mulai_layan[i] = max(waktu_datang[i], selesai_layan[i-1])
        
        selesai_layan[i] = mulai_layan[i] + durasi_layan[i]
        waktu_tunggu[i] = mulai_layan[i] - waktu_datang[i]
        waktu_sistem[i] = selesai_layan[i] - waktu_datang[i]

    return pd.DataFrame({
        'Mahasiswa': [f'M-{i+1:02d}' for i in range(config.n_mahasiswa)],
        'Waktu_Datang': waktu_datang,
        'Durasi_Layanan': durasi_layan,
        'Mulai_Layan': mulai_layan,
        'Selesai_Layan': selesai_layan,
        'Waktu_Tunggu': waktu_tunggu,
        'Waktu_Sistem': waktu_sistem
    })

# ─── HEADER ───────────────────────────────────────────────────────────────────
st.markdown('<div class="main-title">📋 Simulasi Pembagian Lembar Jawaban</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Praktikum 6: Pemodelan Sistem Antrean (M/M/1)</div>', unsafe_allow_html=True)

# ─── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Konfigurasi")
    n_input = st.slider("Jumlah Mahasiswa", 5, 200, 30)
    arr_rate = st.number_input("Rata-rata Kedatangan (Menit)", 0.5, 10.0, 2.0)
    ser_rate = st.number_input("Rata-rata Pelayanan (Menit)", 0.1, 10.0, 1.5)
    seed_input = st.number_input("Random Seed", 0, 999, 42)
    st.divider()
    run_btn = st.button("▶ Jalankan Simulasi", type="primary", use_container_width=True)

# ─── LOGIKA UTAMA ─────────────────────────────────────────────────────────────
if run_btn:
    # Menjalankan simulasi
    config = QueueConfig(n_input, arr_rate, ser_rate, seed_input)
    df = jalankan_simulasi(config)
    
    # 1. Dashboard Hasil
    st.markdown('<div class="section-header">🎯 Hasil Analisis Antrean</div>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{df["Waktu_Tunggu"].mean():.2f}</div>Rata-rata Tunggu</div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{df["Waktu_Sistem"].mean():.2f}</div>Waktu di Sistem</div>', unsafe_allow_html=True)
    with c3:
        util = (df['Durasi_Layanan'].sum() / df['Selesai_Layan'].max()) * 100
        st.markdown(f'<div class="metric-card"><div class="metric-value">{util:.1f}%</div>Utilitas Petugas</div>', unsafe_allow_html=True)
    with c4:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{df["Selesai_Layan"].max():.1f}</div>Total Waktu</div>', unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📊 Visualisasi", "✅ Verifikasi & Validasi", "📋 Log Data"])

    with tab1:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df.index, y=df['Waktu_Datang'], name="Kedatangan", line=dict(color='blue')))
        fig.add_trace(go.Scatter(x=df.index, y=df['Selesai_Layan'], name="Selesai Layan", line=dict(color='red')))
        fig.update_layout(title="Grafik Kumulatif Kedatangan vs Keberangkatan", xaxis_title="Mahasiswa", yaxis_title="Menit", template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.subheader("Verifikasi Model")
        v1 = (df['Waktu_Tunggu'] >= 0).all()
        v2 = (df['Selesai_Layan'] >= df['Mulai_Layan']).all()
        st.write(f"{'✅' if v1 else '❌'} Waktu tunggu tidak negatif")
        st.write(f"{'✅' if v2 else '❌'} Urutan waktu logis (Selesai > Mulai)")
        
        st.subheader("Validasi Teoritis")
        rho = ser_rate / arr_rate
        if rho < 1:
            wq_teori = (rho * ser_rate) / (1 - rho)
            st.write(f"Rata-rata Tunggu Teori: **{wq_teori:.2f} m**")
            st.write(f"Rata-rata Tunggu Simulasi: **{df['Waktu_Tunggu'].mean():.2f} m**")
        else:
            st.warning("⚠️ Utilitas > 100%, sistem tidak stabil secara teoritis.")

    with tab3:
        st.dataframe(df, use_container_width=True)
        st.download_button("Download CSV", df.to_csv(index=False), "log_antrean.csv")
else:
    st.info("Silakan atur parameter di sidebar dan klik 'Jalankan Simulasi'")