"""Dashboard Customer Personality: PT Santapan Nusantara Retail (Modul 6).

Jalankan lokal:  streamlit run app.py
Data: data/marketing_campaign_clean.csv (hasil Modul 4 dan 5 di notebook).
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Dashboard Customer Personality", layout="wide")

DATA = Path(__file__).parent / "data" / "marketing_campaign_clean.csv"
MNT = {"MntWines": "Wine", "MntFruits": "Buah", "MntMeatProducts": "Daging", "MntFishProducts": "Ikan",
       "MntSweetProducts": "Manisan", "MntGoldProds": "Gold"}
KANAL = {"NumWebPurchases": "Web", "NumCatalogPurchases": "Katalog", "NumStorePurchases": "Toko"}
URUT_SEGMEN = ["S1 Premium Tanpa Anak", "S2 Keluarga Mapan Pemburu Diskon", "S3 Keluarga Hemat",
               "S4 Muda Berpendapatan Rendah", "Tidak Tersegmentasi (data tidak lengkap)"]
# Warna mengikuti template slide (biru tua ke biru muda)
BIRU = ["#293e9c", "#3a58e4", "#6984fe", "#9aadff", "#c6d6ff"]
WARNA = dict(zip(URUT_SEGMEN, BIRU[:4] + ["#c3c8d4"]))
WARNA_PRODUK = {"Wine": "#293e9c", "Daging": "#3a58e4", "Ikan": "#6984fe", "Buah": "#9aadff",
                "Manisan": "#c6d6ff", "Gold": "#8a93a8"}
WARNA_KANAL = {"Katalog": "#293e9c", "Toko": "#3a58e4", "Web": "#9aadff"}
px.defaults.template = "plotly_white"
px.defaults.color_discrete_sequence = BIRU


@st.cache_data
def muat_data():
    d = pd.read_csv(DATA)
    d["Segment"] = pd.Categorical(d["Segment"], categories=URUT_SEGMEN, ordered=True)
    return d


df = muat_data()

# ---------------- Filter ----------------
st.sidebar.header("Filter")
segmen = st.sidebar.multiselect("Segmen pelanggan", URUT_SEGMEN, default=URUT_SEGMEN[:4])
inc_min, inc_max = int(df["Income"].min()), int(df["Income"].max())
rentang_income = st.sidebar.slider("Pendapatan (Income)", inc_min, inc_max, (inc_min, inc_max), step=1000)
umur = st.sidebar.multiselect("Kelompok umur", ["18-34", "35-44", "45-54", "55-64", "65+"],
                              default=["18-34", "35-44", "45-54", "55-64", "65+"])
pendidikan = st.sidebar.multiselect("Pendidikan", ["Dasar", "Sarjana", "Pascasarjana"],
                                    default=["Dasar", "Sarjana", "Pascasarjana"])
anak = st.sidebar.radio("Anak di rumah", ["Semua", "Tanpa anak", "Punya anak"], horizontal=True)

f = df[df["Segment"].isin(segmen) & df["Income"].between(*rentang_income) & df["Edu_Level"].isin(pendidikan)
       & (df["Age_Group"].isin(umur) | df["Age_Group"].isna())]
if anak != "Semua":
    f = f[f["Is_Parent"] == (1 if anak == "Punya anak" else 0)]

st.sidebar.caption(f"{len(f):,} dari {len(df):,} pelanggan sesuai filter.")

st.title("Dashboard Customer Personality")
st.caption("PT Santapan Nusantara Retail (fiktif) · data pelanggan, belanja 2 tahun terakhir, dan respons kampanye")

if f.empty:
    st.warning("Tidak ada pelanggan untuk kombinasi filter ini.")
    st.stop()

# ---------------- KPI ----------------
k = st.columns(3) + st.columns(3)
k[0].metric("Jumlah pelanggan", f"{len(f):,}")
k[1].metric("Total belanja 2 tahun", f"{f['MntTotal'].sum():,.0f}")
k[2].metric("Median belanja per pelanggan", f"{f['MntTotal'].median():,.0f}")
k[3].metric("Respons kampanye terakhir", f"{f['Response'].mean():.1%}")
k[4].metric("Pernah terima kampanye 1-5", f"{f['AcceptedAny'].mean():.1%}")
k[5].metric("Rata-rata kunjungan web per bulan", f"{f['NumWebVisitsMonth'].mean():.1f}")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["People & Product", "Promotion", "Place", "Korelasi", "Insight & Catatan"])

# ---------------- People & Product ----------------
with tab1:
    c1, c2 = st.columns(2)
    fig = px.scatter(f, x="Income", y="MntTotal", color="Segment", color_discrete_map=WARNA, opacity=0.6,
                     category_orders={"Segment": URUT_SEGMEN},
                     hover_data=["ID", "Age", "Children"],
                     labels={"MntTotal": "Total belanja 2 tahun", "Income": "Pendapatan"},
                     title="1. Pendapatan vs total belanja per segmen")
    fig.update_layout(legend=dict(orientation="h", y=-0.25))
    c1.plotly_chart(fig, width="stretch")

    porsi = f.groupby("Segment", observed=True)[list(MNT)].sum()
    porsi = porsi.div(porsi.sum(axis=1), axis=0).mul(100).rename(columns=MNT).reset_index() \
        .melt(id_vars="Segment", var_name="Kategori", value_name="Porsi (%)")
    fig = px.bar(porsi, x="Porsi (%)", y="Segment", color="Kategori", orientation="h", text_auto=".0f",
                 color_discrete_map=WARNA_PRODUK,
                 title="2. Porsi belanja per kategori produk tiap segmen")
    fig.update_layout(yaxis_title=None, legend=dict(orientation="h", y=-0.25))
    c2.plotly_chart(fig, width="stretch")

    ringkas = f.groupby("Segment", observed=True).agg(
        Pelanggan=("ID", "size"), Income_median=("Income", "median"), Umur_median=("Age", "median"),
        Anak_rata2=("Children", "mean"), Belanja_median=("MntTotal", "median"), Respons_pct=("Response", "mean"))
    ringkas["Respons_pct"] *= 100
    st.subheader("Profil segmen")
    st.dataframe(ringkas.round(1), width="stretch")

# ---------------- Promotion ----------------
with tab2:
    c1, c2 = st.columns(2)
    r = f.groupby("Segment", observed=True)["Response"].mean().mul(100).reset_index()
    fig = px.bar(r, x="Segment", y="Response", color="Segment", color_discrete_map=WARNA, text_auto=".1f",
                 title="3. Tingkat respons kampanye terakhir per segmen (%)")
    fig.add_hline(y=df["Response"].mean() * 100, line_dash="dot", annotation_text="rata-rata semua pelanggan")
    fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title="% Response")
    c1.plotly_chart(fig, width="stretch")

    r = f.dropna(subset=["TotalAcceptedCmp"]).groupby("TotalAcceptedCmp")["Response"].agg(["mean", "size"]).reset_index()
    r["mean"] *= 100
    fig = px.bar(r, x="TotalAcceptedCmp", y="mean", text=r["mean"].round(0).astype(int).astype(str) + "%",
                 hover_data={"size": True}, labels={"TotalAcceptedCmp": "Jumlah kampanye 1-5 yang diterima",
                                                     "mean": "% Response", "size": "Jumlah pelanggan"},
                 title="4. Respons menurut riwayat menerima kampanye sebelumnya")
    c2.plotly_chart(fig, width="stretch")

    st.markdown("**Apakah responden belanja lebih banyak? Dibandingkan di dalam kuartil pendapatan yang sama**")
    t = f.pivot_table(index="Income_Quartile", columns="Response", values="MntTotal", aggfunc="median")
    t = t.rename(columns={0: "Median belanja: tidak merespons", 1: "Median belanja: merespons"})
    st.dataframe(t.round(0), width="stretch")
    st.caption("Selisih tetap ada di tiap kuartil, tetapi data tidak punya kelompok kontrol, "
               "jadi ini belum membuktikan bahwa promosi menyebabkan pembelian.")

# ---------------- Place ----------------
with tab3:
    c1, c2 = st.columns(2)
    kanal = f.groupby("Segment", observed=True)[list(KANAL)].mean().rename(columns=KANAL).reset_index() \
        .melt(id_vars="Segment", var_name="Kanal", value_name="Rata-rata pembelian")
    fig = px.bar(kanal, x="Segment", y="Rata-rata pembelian", color="Kanal", barmode="group", text_auto=".1f",
                 color_discrete_map=WARNA_KANAL,
                 title="5. Rata-rata pembelian per kanal tiap segmen")
    fig.update_layout(xaxis_title=None, legend=dict(orientation="h", y=-0.3))
    c1.plotly_chart(fig, width="stretch")

    w = f.dropna(subset=["NumWebVisitsMonth"]).copy()
    w["Kunjungan web"] = pd.cut(w["NumWebVisitsMonth"], [-1, 2, 4, 6, 8, 20], labels=["0-2", "3-4", "5-6", "7-8", "9+"])
    w = w.groupby(["Income_Quartile", "Kunjungan web"], observed=True)["MntTotal"].median().reset_index()
    fig = px.line(w, x="Kunjungan web", y="MntTotal", color="Income_Quartile", markers=True,
                  color_discrete_sequence=BIRU[3::-1],
                  labels={"MntTotal": "Median total belanja", "Income_Quartile": "Kuartil pendapatan"},
                  title="6. Kunjungan web vs belanja, dipisah per kuartil pendapatan")
    c2.plotly_chart(fig, width="stretch")

    st.caption("Grafik 6: secara keseluruhan pelanggan yang sering berkunjung ke web belanjanya lebih kecil. "
               "Setelah dipisah per kuartil pendapatan, pola itu hampir hilang: perbedaan utamanya datang dari pendapatan.")

# ---------------- Korelasi ----------------
with tab4:
    kol = {"Income": "Income", "Children": "Anak", "Age": "Umur", "Recency": "Recency", "MntTotal": "Total belanja",
           "MntWines": "Wine", "MntMeatProducts": "Daging", "NumDealsPurchases": "Beli diskon",
           "NumWebPurchases": "Beli web", "NumCatalogPurchases": "Beli katalog", "NumStorePurchases": "Beli toko",
           "NumWebVisitsMonth": "Kunjungan web", "TotalAcceptedCmp": "Kampanye diterima", "Response": "Response"}
    kor = f[list(kol)].rename(columns=kol).corr(method="spearman").round(2)
    fig = px.imshow(kor, text_auto=True, color_continuous_scale=[[0, "#e07a5f"], [0.5, "#ffffff"], [1, "#293e9c"]],
                    zmin=-1, zmax=1, aspect="auto",
                    title="7. Korelasi Spearman People, Product, Promotion, Place (mengikuti filter)")
    fig.update_layout(height=620)
    st.plotly_chart(fig, width="stretch")
    st.caption("Korelasi menunjukkan hubungan, bukan sebab-akibat.")

# ---------------- Insight ----------------
with tab5:
    st.markdown("""
**Insight utama (seluruh data)**
1. **Pendapatan paling menentukan nilai belanja** (korelasi sekitar 0,85). Keluarga dengan anak belanja lebih kecil
   di setiap tingkat pendapatan. Faktor pengganggu yang mungkin: umur dan tahap hidup.
2. **Riwayat menerima kampanye adalah penanda respons terkuat** (sekitar 8% bila belum pernah, di atas 50% bila
   pernah menerima 2 kampanye atau lebih). Pendapatan ikut memengaruhi, dan tanpa kelompok kontrol belum bisa
   disimpulkan bahwa promosi menaikkan pembelian.
3. **Katalog paling erat dengan belanja tinggi** (korelasi sekitar 0,9). Kunjungan web yang sering tampak berkaitan
   dengan belanja kecil, tetapi itu terutama karena pendapatan (lihat grafik 6).
4. **Pelanggan yang baru berbelanja (Recency 0 sampai 30 hari) lebih responsif** daripada yang lama tidak berbelanja.

**Definisi KPI**
- Total belanja: jumlah MntWines s.d. MntGoldProds (2 tahun terakhir), satuan mata uang tidak disebutkan di data.
- Respons kampanye terakhir: persentase pelanggan dengan Response = 1.
- Pernah terima kampanye: persentase pelanggan yang menerima minimal satu dari kampanye 1 sampai 5.

**Keterbatasan**
- Data observasional satu periode; tidak ada kelompok kontrol, biaya kampanye, atau tanggal transaksi.
- 26 nilai Income diisi median per pendidikan (ditandai `flag_income_imputasi`).
- Segmen berasal dari K-Means (k = 4) dan bisa berubah bila fitur atau k diganti.
""")

st.caption("Sumber: marketing_campaign_peserta.csv, dibersihkan dan disegmentasi di notebook analisis.")
