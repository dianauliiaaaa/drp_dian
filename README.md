# Dashboard Keamanan Jaringan

Dashboard Streamlit dari data log deteksi ancaman siber
(`cybersecurity_threat_detection_logs.csv`) yang sudah dibersihkan.

## Isi
- Dataset bersih (tab Data)
- 6 kartu KPI
- Filter: tanggal, protokol, label ancaman, tindakan firewall, jenis log
- 6 grafik, tiap grafik menjawab satu pertanyaan (pakai pivot table)

## Cara menjalankan
1. `pip install -r requirements.txt`
2. Taruh `04_data_bersih.csv` di folder `data/` (data bersih juga ada di
   link Google Drive pada README repo)
3. `streamlit run app.py`
