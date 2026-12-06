# analisis.py
# Tujuan: menyiapkan angka-angka untuk dashboard keamanan jaringan
# (KPI utama, perbandingan per kategori, tren per bulan, dan tabel silang)

import os
import pandas as pd

# folder tempat menyimpan semua hasil
folder = "hasil_analisis"
os.makedirs(folder, exist_ok=True)

# 1. baca data bersih
df = pd.read_csv("04_data_bersih.csv", parse_dates=["timestamp"])
print(df.shape)
print(df.dtypes)

# 2. peta kolom
peta = pd.DataFrame({
    "peran": ["Waktu", "Angka", "Kategori", "Kategori", "Kategori",
              "Kategori", "Identitas", "Identitas"],
    "kolom": ["timestamp", "bytes_transferred", "protocol", "action",
              "threat_label", "log_type", "source_ip", "dest_ip"],
})
peta.to_csv(f"{folder}/01_peta_kolom.csv", index=False)

# 3. kolom turunan dari timestamp
df["tahun"] = df["timestamp"].dt.year
df["kuartal"] = df["timestamp"].dt.quarter
df["bulan"] = df["timestamp"].dt.to_period("M").dt.to_timestamp()

# 4. KPI
total_log = len(df)
total_bytes = df["bytes_transferred"].sum()
rata2_bytes = total_bytes / total_log
source_unik = df["source_ip"].nunique()
dest_unik = df["dest_ip"].nunique()

print("Total log      :", total_log)
print("Total bytes    :", total_bytes)
print("Rata-rata bytes:", round(rata2_bytes))
print("Source IP unik :", source_unik)
print("Dest IP unik   :", dest_unik)

kpi = pd.DataFrame({
    "kpi": ["Total log", "Total bytes", "Rata-rata bytes",
            "Source IP unik", "Dest IP unik"],
    "nilai": [total_log, total_bytes, round(rata2_bytes, 2),
              source_unik, dest_unik],
})
kpi.to_csv(f"{folder}/02_kpi.csv", index=False)

# 5. ringkasan per kategori (diurutkan dari terbesar)
for kolom in ["protocol", "action", "threat_label", "log_type"]:
    ringkas = df.groupby(kolom).agg(
        total_bytes=("bytes_transferred", "sum"),
        banyak_log=("timestamp", "count"),
        rata2_bytes=("bytes_transferred", "mean"),
    ).sort_values("total_bytes", ascending=False).round(2)
    print(ringkas)
    ringkas.to_csv(f"{folder}/03_ringkasan_per_{kolom}.csv")

# 6. tren per bulan
per_bulan = df.groupby("bulan", as_index=False).agg(
    total_bytes=("bytes_transferred", "sum"),
    banyak_log=("timestamp", "count"),
)
print(per_bulan.head())
per_bulan.to_csv(f"{folder}/04_tren_per_bulan.csv", index=False)

# pertumbuhan per tahun (kalau cuma 1 tahun hasilnya NaN)
per_tahun = df.groupby("tahun", as_index=False).agg(
    total_bytes=("bytes_transferred", "sum"),
    banyak_log=("timestamp", "count"),
)
per_tahun["pertumbuhan"] = per_tahun["total_bytes"].pct_change()
print(per_tahun)
per_tahun.to_csv(f"{folder}/05_pertumbuhan_per_tahun.csv", index=False)

# bulan paling tinggi
tertinggi = per_bulan.loc[per_bulan["total_bytes"].idxmax()]
print("Bulan tertinggi:", tertinggi["bulan"], tertinggi["total_bytes"])
tertinggi.to_frame().T.to_csv(f"{folder}/06_bulan_tertinggi.csv", index=False)

# peringkat: 5 tertinggi per protocol dan threat_label, serta porsinya
top_protocol = df.groupby("protocol")["bytes_transferred"].sum().nlargest(5)
top_protocol.to_csv(f"{folder}/07_top5_protocol.csv")

top_ip = df["source_ip"].value_counts().head(5)
top_ip.to_csv(f"{folder}/08_top5_source_ip.csv")

porsi = df["threat_label"].value_counts(normalize=True).round(4)
print(porsi)
porsi.to_csv(f"{folder}/09_porsi_threat_label.csv")

# 7. tabel silang threat_label x protocol
silang = df.pivot_table(
    index="threat_label",
    columns="protocol",
    values="bytes_transferred",
    aggfunc="sum",
)
print(silang)
silang.to_csv(f"{folder}/10_pivot_threat_label_x_protocol.csv")

print("Selesai, hasil ada di folder", folder)
