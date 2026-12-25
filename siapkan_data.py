# siapkan_data.py
# (opsional) bikin versi kecil dari data bersih: data/data_bersih.csv.gz
# jalankan: python siapkan_data.py
from pathlib import Path

import pandas as pd

folder = Path(__file__).parent
asal = None
for f in [folder / "data" / "04_data_bersih.csv", folder / "04_data_bersih.csv",
          folder.parent / "04_data_bersih.csv", folder.parent.parent / "04_data_bersih.csv"]:
    if f.exists():
        asal = f
        break
if asal is None:
    raise SystemExit("04_data_bersih.csv tidak ketemu")

df = pd.read_csv(asal)
tujuan = folder / "data" / "data_bersih.csv.gz"
df.to_csv(tujuan, index=False)
print("Tersimpan:", tujuan, round(tujuan.stat().st_size / 1e6, 1), "MB")
