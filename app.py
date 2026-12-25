# app.py
# Dashboard keamanan jaringan (data log deteksi ancaman siber)
# Cara jalan: streamlit run app.py

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Dashboard Keamanan Jaringan", layout="wide")

# warna grafik
BIRU = "#2E86AB"
JINGGA = "#D97706"
MERAH = "#C0392B"
warna_label = {"Suspicious": JINGGA, "Malicious": MERAH}

# ---------- cari file data bersih ----------
folder = Path(__file__).parent
daftar_file = [
    folder / "data" / "data_bersih.csv.gz",
    folder / "data" / "04_data_bersih.csv",
    folder / "data" / "data_bersih.csv",
    folder / "04_data_bersih.csv",
    folder.parent / "04_data_bersih.csv",
    folder.parent.parent / "04_data_bersih.csv",
]
berkas = None
for f in daftar_file:
    if f.exists():
        berkas = f
        break

if berkas is None:
    st.error("File data bersih belum ada. Taruh 04_data_bersih.csv di folder data/ "
             "lalu refresh halaman.")
    st.stop()


# ---------- baca data ----------
@st.cache_data
def muat_data(berkas):
    # pemisah file bisa koma atau titik koma
    sep = ","
    if len(pd.read_csv(berkas, sep=",", nrows=0).columns) == 1:
        sep = ";"
    kolom_teks = ["source_ip", "dest_ip", "protocol", "action",
                  "threat_label", "log_type", "user_agent", "request_path"]
    df = pd.read_csv(berkas, sep=sep, parse_dates=["timestamp"],
                     dtype={k: "category" for k in kolom_teks})
    df["bulan"] = df["timestamp"].dt.to_period("M").dt.to_timestamp()
    return df


def titik(angka):
    # 1048575 -> 1.048.575
    return f"{angka:,.0f}".replace(",", ".")


df = muat_data(berkas)

# ---------- filter di sidebar ----------
st.sidebar.header("Filter")

tgl_min = df["timestamp"].min().date()
tgl_max = df["timestamp"].max().date()
rentang = st.sidebar.date_input("Rentang tanggal", value=(tgl_min, tgl_max),
                                min_value=tgl_min, max_value=tgl_max,
                                format="DD/MM/YYYY")

semua_protocol = sorted(df["protocol"].astype(str).unique())
pilih_protocol = st.sidebar.multiselect("Protokol", semua_protocol,
                                        default=semua_protocol)

semua_label = sorted(df["threat_label"].astype(str).unique())
pilih_label = st.sidebar.multiselect("Label ancaman", semua_label,
                                     default=semua_label)

semua_action = sorted(df["action"].astype(str).unique())
pilih_action = st.sidebar.multiselect("Tindakan firewall", semua_action,
                                      default=semua_action)

semua_log = sorted(df["log_type"].astype(str).unique())
pilih_log = st.sidebar.multiselect("Jenis log", semua_log, default=semua_log)

ukuran = st.sidebar.radio("Ukuran pada grafik",
                          ["Jumlah log", "Volume data (byte)"])
if ukuran == "Jumlah log":
    fungsi = "count"
else:
    fungsi = "sum"

if len(rentang) != 2:
    st.info("Pilih tanggal akhirnya juga.")
    st.stop()

# ---------- saring data sesuai filter ----------
awal = pd.Timestamp(rentang[0])
akhir = pd.Timestamp(rentang[1]) + pd.Timedelta(days=1)

cocok = (df["protocol"].isin(pilih_protocol)
         & df["threat_label"].isin(pilih_label)
         & df["action"].isin(pilih_action)
         & df["log_type"].isin(pilih_log)
         & (df["timestamp"] >= awal)
         & (df["timestamp"] < akhir))
data = df[cocok]

if data.empty:
    st.warning("Data kosong, coba longgarkan filternya.")
    st.stop()

# ---------- judul dan KPI ----------
st.title("Dashboard Keamanan Jaringan")
st.caption(f"{titik(len(data))} dari {titik(len(df))} log ditampilkan")

total_log = len(data)
total_byte = data["bytes_transferred"].sum()
jumlah_ancaman = (data["threat_label"] != "Benign").sum()

k1, k2, k3 = st.columns(3)
k1.metric("Total log", titik(total_log))
k2.metric("Total data ditransfer", f"{total_byte / 1e9:.2f} GB")
k3.metric("Rata-rata byte per log", titik(total_byte / total_log))

k4, k5, k6 = st.columns(3)
k4.metric("Log ancaman (Suspicious + Malicious)",
          f"{jumlah_ancaman / total_log * 100:.1f}%")
k5.metric("Source IP unik", titik(data["source_ip"].nunique()))
k6.metric("Dest IP unik", titik(data["dest_ip"].nunique()))

# ---------- isi dashboard ----------
tab1, tab2, tab3 = st.tabs(["Tren", "Ancaman", "Data"])

with tab1:
    st.subheader("Bagaimana tren lalu lintas per bulan, dan kapan puncaknya?")
    tren = data.groupby("bulan", as_index=False, observed=True).agg(
        nilai=("bytes_transferred", fungsi))
    fig = px.line(tren, x="bulan", y="nilai", markers=True,
                  title=ukuran + " per bulan",
                  color_discrete_sequence=[BIRU])
    fig.update_yaxes(rangemode="tozero")
    st.plotly_chart(fig)

    puncak = tren.loc[tren["nilai"].idxmax()]
    st.caption(f"Bulan tertinggi: {puncak['bulan']:%m/%Y} "
               f"({titik(puncak['nilai'])})")

    st.subheader("Apakah log ancaman bertambah dari bulan ke bulan?")
    pv_bulan = data.pivot_table(index="bulan", columns="threat_label",
                                values="bytes_transferred", aggfunc=fungsi,
                                observed=True, fill_value=0)
    pv_bulan.columns = pv_bulan.columns.astype(str)
    kolom_ancaman = [k for k in pv_bulan.columns if k != "Benign"]
    if len(kolom_ancaman) > 0:
        fig = px.line(pv_bulan[kolom_ancaman], markers=True,
                      title="Log ancaman per bulan (" + ukuran + ")",
                      color_discrete_map=warna_label)
        fig.update_yaxes(rangemode="tozero")
        st.plotly_chart(fig)
    else:
        st.info("Tidak ada log ancaman dengan filter ini.")

with tab2:
    st.subheader("Protokol mana yang paling sering terkena ancaman?")
    pv_prot = data.pivot_table(index="protocol", columns="threat_label",
                               values="bytes_transferred", aggfunc=fungsi,
                               observed=True, fill_value=0)
    pv_prot.index = pv_prot.index.astype(str)
    pv_prot.columns = pv_prot.columns.astype(str)
    # ubah jadi persen dari total tiap protokol
    persen_prot = pv_prot.div(pv_prot.sum(axis=1), axis=0) * 100
    kolom_ancaman = [k for k in persen_prot.columns if k != "Benign"]
    if len(kolom_ancaman) > 0:
        panjang = persen_prot[kolom_ancaman].reset_index().melt(
            id_vars="protocol", var_name="Label", value_name="persen")
        fig = px.bar(panjang, x="persen", y="protocol", color="Label",
                     orientation="h", text_auto=".1f",
                     title="Porsi ancaman di tiap protokol (%)",
                     color_discrete_map=warna_label)
        fig.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig)
        with st.expander("Lihat pivot table-nya"):
            st.dataframe(persen_prot.round(2))
    else:
        st.info("Tidak ada log ancaman dengan filter ini.")

    kiri, kanan = st.columns(2)

    with kiri:
        st.subheader("Apakah firewall membedakan ancaman dari lalu lintas normal?")
        pv_act = data.pivot_table(index="threat_label", columns="action",
                                  values="bytes_transferred", aggfunc=fungsi,
                                  observed=True, fill_value=0)
        pv_act.index = pv_act.index.astype(str)
        pv_act.columns = pv_act.columns.astype(str)
        persen_act = pv_act.div(pv_act.sum(axis=1), axis=0) * 100
        fig = px.imshow(persen_act, text_auto=".1f", aspect="auto",
                        color_continuous_scale="Blues",
                        title="Tindakan firewall tiap label (%)")
        fig.update_coloraxes(showscale=False)
        st.plotly_chart(fig)

    with kanan:
        st.subheader("Jenis log mana yang paling banyak mendeteksi ancaman?")
        pv_log = data.pivot_table(index="log_type", columns="threat_label",
                                  values="bytes_transferred", aggfunc=fungsi,
                                  observed=True, fill_value=0)
        pv_log.index = pv_log.index.astype(str)
        pv_log.columns = pv_log.columns.astype(str)
        persen_log = pv_log.div(pv_log.sum(axis=1), axis=0) * 100
        kolom_ancaman = [k for k in persen_log.columns if k != "Benign"]
        if len(kolom_ancaman) > 0:
            panjang = persen_log[kolom_ancaman].reset_index().melt(
                id_vars="log_type", var_name="Label", value_name="persen")
            fig = px.bar(panjang, x="log_type", y="persen", color="Label",
                         barmode="group", text_auto=".1f",
                         title="Porsi ancaman di tiap jenis log (%)",
                         color_discrete_map=warna_label)
            st.plotly_chart(fig)

    st.subheader("Source IP mana yang perlu diselidiki lebih dulu?")
    ancaman = data[data["threat_label"] != "Benign"]
    if ancaman.empty:
        st.info("Tidak ada log ancaman dengan filter ini.")
    else:
        top_ip = (ancaman.groupby("source_ip", observed=True)
                  ["bytes_transferred"].agg(fungsi).nlargest(10).reset_index())
        top_ip["source_ip"] = top_ip["source_ip"].astype(str)
        fig = px.bar(top_ip, x="bytes_transferred", y="source_ip",
                     orientation="h",
                     title="10 source IP dengan ancaman terbanyak (" + ukuran + ")",
                     color_discrete_sequence=[MERAH])
        fig.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig)

with tab3:
    st.subheader("Dataset bersih")
    st.write(f"Setelah filter: {titik(len(data))} baris dari "
             f"{titik(len(df))} baris. Yang ditampilkan 1.000 log terbaru.")
    kolom_tampil = ["timestamp", "source_ip", "dest_ip", "protocol", "action",
                    "threat_label", "log_type", "bytes_transferred",
                    "user_agent", "request_path"]
    contoh = data.nlargest(1000, "timestamp")[kolom_tampil]
    st.dataframe(contoh, hide_index=True)
    st.download_button("Unduh 1.000 baris ini (CSV)",
                       data=contoh.to_csv(index=False).encode("utf-8"),
                       file_name="log_terfilter.csv", mime="text/csv")

    with st.expander("Proses cleaning yang sudah dilakukan"):
        st.write("- Spasi berlebih di kolom teks dihapus (str.strip)")
        st.write("- Huruf kategori diseragamkan (str.title)")
        st.write("- request_path yang kosong diisi unknown")
        st.write("- Baris duplikat dihapus")
        st.write("- timestamp diubah ke tipe tanggal")
