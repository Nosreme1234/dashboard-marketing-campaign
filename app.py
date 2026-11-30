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
st.caption("PT Santapan Nusantara Retail · data pelanggan, belanja 2 tahun terakhir, dan respons kampanye")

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

tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs(["P1 People: Profil Belanja", "P2 Product & Segmen", "P3 Promotion",
                                               "P4 Place", "Korelasi", "Insight & Catatan"])


def median_belanja(kolom, label):
    """Median total belanja dan jumlah pelanggan per kelompok (untuk pertanyaan 1)."""
    d = f.dropna(subset=[kolom])
    kunci = d[kolom].astype("Int64").astype(str) + " anak" if kolom == "Children" else d[kolom].astype(str)
    return d.groupby(kunci)["MntTotal"].agg(Median="median", Pelanggan="size").rename_axis(label).reset_index()


# ---------------- P1 People: profil pelanggan dengan belanja terbesar ----------------
with tab0:
    st.markdown("**Pertanyaan 1 (People):** bagaimana median total belanja 2 tahun terakhir berbeda menurut "
                "kuartil pendapatan, jumlah anak di rumah, dan kelompok umur?")
    p1 = [("Income_Quartile", "Kuartil pendapatan"), ("Children", "Jumlah anak"), ("Age_Group", "Kelompok umur")]
    hasil = {label: median_belanja(kolom, label) for kolom, label in p1}
    angka = {"Kuartil pendapatan": "Income", "Jumlah anak": "Children", "Kelompok umur": "Age"}
    rho = {label: f[[kol, "MntTotal"]].astype(float).corr(method="spearman").iloc[0, 1] for label, kol in angka.items()}

    # Pendidikan dan status pernikahan sebagai pelengkap; status "Tidak Diketahui" (4 orang) tidak ditampilkan
    pelengkap = [("Edu_Level", "Pendidikan", ["Dasar", "Sarjana", "Pascasarjana"]),
                 ("Living_With", "Status pernikahan", ["Berpasangan", "Sendiri"])]
    tambahan = {}
    for kolom, label, urut in pelengkap:
        t = median_belanja(kolom, label)
        tambahan[label] = t[t[label].isin(urut)].sort_values(label, key=lambda s: s.map(urut.index))

    def daftar(label):
        t = tambahan[label]
        return ", ".join(f"{k} ({v:,.0f})" for k, v in zip(t[label], t["Median"])) or "tidak ada data"

    top = {label: t.loc[t["Median"].idxmax()] for label, t in hasil.items()}
    st.info(
        f"**Jawaban:** median belanja tertinggi ada pada kuartil pendapatan **{top['Kuartil pendapatan'].iloc[0]}** "
        f"({top['Kuartil pendapatan']['Median']:,.0f}), rumah tangga dengan **{top['Jumlah anak'].iloc[0]}** "
        f"({top['Jumlah anak']['Median']:,.0f}), dan kelompok umur **{top['Kelompok umur'].iloc[0]}** "
        f"({top['Kelompok umur']['Median']:,.0f}). Korelasi Spearman dengan total belanja: pendapatan "
        f"{rho['Kuartil pendapatan']:.2f}, jumlah anak {rho['Jumlah anak']:.2f}, umur {rho['Kelompok umur']:.2f}. "
        "Jadi penentu utama belanja adalah pendapatan dan jumlah anak; pengaruh umur lemah. "
        f"Sebagai pelengkap (P1e, P1f), median menurut pendidikan: {daftar('Pendidikan')}; "
        f"menurut status pernikahan: {daftar('Status pernikahan')}.")

    cols = st.columns(3)
    for (kolom, label), c, kode in zip(p1, cols, "abc"):
        fig = px.bar(hasil[label], x=label, y="Median", text_auto=",.0f", hover_data={"Pelanggan": True},
                     color_discrete_sequence=[BIRU[1]], labels={"Median": "Median belanja 2 tahun"},
                     title=f"P1{kode}. Median belanja per {label.lower()}")
        c.plotly_chart(fig, width="stretch")

    s = f.dropna(subset=["Is_Parent"]).assign(Anak=lambda x: x["Is_Parent"].map({0: "Tanpa anak", 1: "Punya anak"}))
    s = s.groupby(["Income_Quartile", "Anak"], observed=True)["MntTotal"].median().reset_index()
    fig = px.bar(s, x="Income_Quartile", y="MntTotal", color="Anak", barmode="group", text_auto=",.0f",
                 color_discrete_map={"Tanpa anak": BIRU[0], "Punya anak": BIRU[3]},
                 labels={"Income_Quartile": "Kuartil pendapatan", "MntTotal": "Median belanja 2 tahun"},
                 title="P1d. Median belanja tanpa vs punya anak di dalam kuartil pendapatan yang sama")
    st.plotly_chart(fig, width="stretch")

    for (kolom, label, urut), c, kode in zip(pelengkap, st.columns(2), "ef"):
        fig = px.bar(tambahan[label], x=label, y="Median", text_auto=",.0f", hover_data={"Pelanggan": True},
                     category_orders={label: urut}, color_discrete_sequence=[BIRU[2]],
                     labels={"Median": "Median belanja 2 tahun"},
                     title=f"P1{kode}. Median belanja per {label.lower()}")
        c.plotly_chart(fig, width="stretch")

# ---------------- P2 Product & Segmen ----------------
with tab1:
    st.markdown("**Pertanyaan 2 (Product):** berapa porsi nilai belanja tiap kategori produk pada masing-masing "
                "segmen? Lihat grafik 2.")
    c1, c2 = st.columns(2)
    fig = px.scatter(f, x="Income", y="MntTotal", color="Segment", color_discrete_map=WARNA, opacity=0.6,
                     category_orders={"Segment": URUT_SEGMEN},
                     hover_data=["ID", "Age", "Children"],
                     labels={"MntTotal": "Total belanja 2 tahun", "Income": "Pendapatan"},
                     title="1. Pendapatan vs total belanja per segmen")
    fig.update_layout(legend=dict(orientation="h", y=-0.25))
    c1.plotly_chart(fig, width="stretch")

    lebar = f.groupby("Segment", observed=True)[list(MNT)].sum()
    lebar = lebar.div(lebar.sum(axis=1), axis=0).mul(100).rename(columns=MNT)
    total = f[list(MNT)].sum().rename(MNT)
    total = total / total.sum() * 100
    kode = lambda s: str(s).split(" ")[0]
    st.info(f"**Jawaban:** dari seluruh belanja, wine {total['Wine']:.1f}% dan daging {total['Daging']:.1f}%. "
            f"Porsi daging tertinggi di {kode(lebar['Daging'].idxmax())} ({lebar['Daging'].max():.0f}%), wine tertinggi "
            f"di {kode(lebar['Wine'].idxmax())} ({lebar['Wine'].max():.0f}%), dan Gold tertinggi di "
            f"{kode(lebar['Gold'].idxmax())} ({lebar['Gold'].max():.0f}%). Angka lengkap ada di grafik 2.")
    porsi = lebar.reset_index().melt(id_vars="Segment", var_name="Kategori", value_name="Porsi (%)")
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

# ---------------- P3 Promotion ----------------
with tab2:
    st.markdown("**Pertanyaan 3 (Promotion):** berapa tingkat respons per segmen dan menurut jumlah kampanye "
                "sebelumnya, dan apakah selisih belanja responden tetap ada setelah pendapatan dikendalikan?")
    rs = f.groupby("Segment", observed=True)["Response"].mean().mul(100)
    rk = f.dropna(subset=["TotalAcceptedCmp"]).groupby("TotalAcceptedCmp")["Response"].mean().mul(100)
    tq = f.pivot_table(index="Income_Quartile", columns="Response", values="MntTotal", aggfunc="median")
    lebih = int((tq.get(1) > tq.get(0)).sum()) if {0, 1} <= set(tq.columns) else 0
    st.info(f"**Jawaban:** respons tertinggi di {str(rs.idxmax()).split(' ')[0]} ({rs.max():.1f}%) dan terendah di "
            f"{str(rs.idxmin()).split(' ')[0]} ({rs.min():.1f}%). Respons naik dari {rk.iloc[0]:.1f}% pada pelanggan yang "
            f"belum pernah menerima kampanye menjadi {rk.max():.1f}% (grafik 4). Di {lebih} dari {len(tq)} kuartil "
            "pendapatan, pelanggan yang merespons belanja lebih besar (tabel di bawah), jadi selisihnya tetap ada setelah "
            "pendapatan dikendalikan, tetapi belum membuktikan sebab-akibat.")
    c1, c2 = st.columns(2)
    r = rs.reset_index()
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

# ---------------- P4 Place ----------------
with tab3:
    st.markdown("**Pertanyaan 4 (Place):** kanal pembelian mana yang paling erat dengan total belanja, dan "
                "bagaimana hubungan kunjungan situs web dengan pembelian?")
    rho_k = pd.Series({nama: f[[kol, "MntTotal"]].astype(float).corr(method="spearman").iloc[0, 1]
                       for kol, nama in {**KANAL, "NumWebVisitsMonth": "Kunjungan web"}.items()})
    dalam = [g[["NumWebVisitsMonth", "MntTotal"]].astype(float).corr(method="spearman").iloc[0, 1]
             for _, g in f.groupby("Income_Quartile", observed=True) if len(g) > 2]
    st.info(f"**Jawaban:** kanal yang paling erat dengan total belanja adalah "
            f"{rho_k.drop('Kunjungan web').idxmax().lower()} (korelasi {rho_k.drop('Kunjungan web').max():.2f}). "
            f"Kunjungan web berkorelasi {rho_k['Kunjungan web']:.2f} dengan belanja secara keseluruhan, tetapi di dalam "
            f"kuartil pendapatan yang sama justru {min(dalam):+.2f} sampai {max(dalam):+.2f}: hubungan negatifnya datang dari "
            "pendapatan, bukan dari kunjungan web (grafik 6).")
    fig = px.bar(rho_k.round(2).rename_axis("Kanal").reset_index(name="Korelasi"), x="Kanal", y="Korelasi",
                 text_auto=".2f", color_discrete_sequence=[BIRU[1]],
                 title="P4a. Korelasi Spearman tiap kanal dan kunjungan web dengan total belanja")
    st.plotly_chart(fig, width="stretch")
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

# ---------------- Insight ----------------
with tab5:
    st.markdown("""
**Insight utama (seluruh data)**
1. **Pendapatan paling menentukan nilai belanja** (korelasi sekitar 0,85; median belanja naik dari sekitar 50 di
   kuartil terendah ke sekitar 1.370 di kuartil tertinggi). Keluarga dengan anak belanja lebih kecil di setiap tingkat
   pendapatan (korelasi jumlah anak sekitar −0,48). Umur hanya berhubungan lemah (sekitar 0,16). Jadi profil dengan
   belanja terbesar adalah pendapatan tinggi dan tanpa anak (tab P1).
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

