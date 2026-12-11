"""
Pengolahan data GPS mobilitas harian pekerja kebun.

Versi lokal dari notebook/pengolahan_data.ipynb (tanpa Google Colab).
Menghasilkan lima berkas di data/processed/ yang dipakai dashboard Tableau.

Cara pakai (dari folder utama repositori):
    pip install pandas numpy
    python scripts/olah_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "dataset_visdat_mentah.csv"
OUT = ROOT / "data" / "processed"

# PARAMETER
INTERVAL = 11            # detik antar rekaman GPS
AMBANG = 0.5             # m/s; speed >= ini dianggap bergerak
JEDA_GABUNG = 3 * 60     # diam < 3 menit di antara dua gerak = 1 perjalanan yang sama
MIN_BERHENTI = 5 * 60    # titik berhenti = diam >= 5 menit

# Jadwal kerja: (batas atas detik sejak tengah malam, urutan, fase, keterangan)
JADWAL = [
    (7 * 3600,         0, "Sebelum jam kerja",                "di luar jam kerja"),
    (10 * 3600,        1, "Kerja pagi",                       "kerja"),
    (10 * 3600 + 1800, 2, "Istirahat sarapan",                "istirahat"),
    (12 * 3600,        3, "Kerja lanjutan",                   "kerja"),
    (13 * 3600,        4, "Istirahat makan siang dan sholat", "istirahat"),
    (14 * 3600 + 1800, 5, "Kerja sore",                       "kerja"),
    (24 * 3600,        6, "Setelah jam pulang",               "di luar jam kerja"),
]


def cari_fase(s):
    for batas, urut, fase, ket in JADWAL:
        if s < batas:
            return urut, fase, ket


def tambah_jadwal(df):
    """Tahap 1: tambah kolom jadwal kerja dan status gerak."""
    # Jam pada kolom time diperlakukan sebagai waktu setempat (WITA)
    t = pd.to_datetime(df["time"]).dt.tz_localize(None)
    detik = t.dt.hour * 3600 + t.dt.minute * 60 + t.dt.second
    hasil = detik.map(cari_fase)

    df.insert(1, "ket", hasil.map(lambda a: a[2]))
    df["jam_lokal"] = t.dt.strftime("%H:%M:%S")
    df["urutan_fase"] = hasil.map(lambda a: a[0])
    df["fase_jadwal"] = hasil.map(lambda a: a[1])
    df["status_gerak"] = (df["speed"] >= AMBANG).map({True: "Bergerak", False: "Diam"})
    return df


def olah(d):
    """Tahap 2: jarak, perjalanan, titik berhenti, ringkasan."""
    d["jam"] = d["jam_lokal"].str[:2].astype(int)
    d["menit_ke"] = np.arange(len(d)) * INTERVAL / 60

    # jarak antar titik berurutan (rumus Haversine, meter)
    R, p = 6371000, np.pi / 180
    a, b, c, e = d["lat"].shift(), d["lon"].shift(), d["lat"], d["lon"]
    d["jarak_m"] = (2 * R * np.arcsin(np.sqrt(
        np.sin((c - a) * p / 2) ** 2
        + np.cos(a * p) * np.cos(c * p) * np.sin((e - b) * p / 2) ** 2))).fillna(0)

    d["bergerak"] = (d["speed"] >= AMBANG).astype(int)
    d["speed_kmh"] = d["speed"] * 3.6
    d["kelas_kecepatan"] = pd.cut(
        d["speed"], [-1, AMBANG, 1.5, 3, 6, 99],
        labels=["Diam (<0,5 m/s)", "Sangat lambat", "Jalan kaki (1,5-3)",
                "Kendaraan pelan (3-6)", "Kendaraan cepat (>6)"])

    # perjalanan (trip_id)
    trip = np.zeros(len(d), dtype=int)
    tid, terakhir = 0, None
    for i in np.where(d["bergerak"] == 1)[0]:
        if terakhir is None or (i - terakhir) * INTERVAL > JEDA_GABUNG:
            tid += 1
        trip[i] = tid
        terakhir = i
    for t in range(1, tid + 1):  # isi jeda pendek di dalam perjalanan
        ii = np.where(trip == t)[0]
        trip[ii[0]:ii[-1] + 1] = t
    d["trip_id"] = trip

    rows = []
    for t in range(1, tid + 1):
        x = d[d["trip_id"] == t]
        rows.append(dict(
            trip_id=t, mulai=x["jam_lokal"].iloc[0], selesai=x["jam_lokal"].iloc[-1],
            fase_mulai=x["fase_jadwal"].iloc[0], fase_selesai=x["fase_jadwal"].iloc[-1],
            durasi_menit=len(x) * INTERVAL / 60, jarak_km=x["jarak_m"].sum() / 1000,
            kecepatan_rata_kmh=x["speed"][x["bergerak"] == 1].mean() * 3.6,
            kecepatan_maks_kmh=x["speed"].max() * 3.6,
            lat_awal=x["lat"].iloc[0], lon_awal=x["lon"].iloc[0],
            lat_akhir=x["lat"].iloc[-1], lon_akhir=x["lon"].iloc[-1]))
    trips = pd.DataFrame(rows)

    # titik berhenti (diam >= 5 menit)
    d["seg"] = (d["trip_id"] != d["trip_id"].shift()).cumsum()
    rows = []
    for _, x in d[d["trip_id"] == 0].groupby("seg"):
        if len(x) * INTERVAL >= MIN_BERHENTI:
            fm = (x["fase_jadwal"].value_counts() * INTERVAL / 60).round(1).to_dict()
            rows.append(dict(
                mulai=x["jam_lokal"].iloc[0], selesai=x["jam_lokal"].iloc[-1],
                durasi_menit=len(x) * INTERVAL / 60,
                lat=x["lat"].mean(), lon=x["lon"].mean(),
                fase_dominan=x["fase_jadwal"].mode()[0],
                fase_tercakup="; ".join(f"{k} {v:g} mnt" for k, v in fm.items())))
    stops = pd.DataFrame(rows)
    stops.insert(0, "stop_id", range(1, len(stops) + 1))
    stops["persen_dari_total"] = stops["durasi_menit"] / (len(d) * INTERVAL / 60) * 100

    # ringkasan per fase dan per jam
    fase = d.groupby(["urutan_fase", "fase_jadwal", "ket"]).agg(
        durasi_menit=("bergerak", lambda s: len(s) * INTERVAL / 60),
        menit_bergerak=("bergerak", lambda s: s.sum() * INTERVAL / 60),
        jarak_km=("jarak_m", lambda s: s.sum() / 1000)).reset_index()
    fase["persen_bergerak"] = fase["menit_bergerak"] / fase["durasi_menit"] * 100
    fase["kontribusi_jarak_persen"] = fase["jarak_km"] / fase["jarak_km"].sum() * 100

    jam = d.groupby("jam").agg(
        menit_bergerak=("bergerak", lambda s: s.sum() * INTERVAL / 60),
        jarak_km=("jarak_m", lambda s: s.sum() / 1000)).reset_index()

    return d, trips, stops, fase, jam


def main():
    df = pd.read_csv(RAW)
    d, trips, stops, fase, jam = olah(tambah_jadwal(df))

    OUT.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT / "gps_olahan.csv", index=False)
    trips.round(3).to_csv(OUT / "perjalanan.csv", index=False)
    stops.round(4).to_csv(OUT / "titik_berhenti.csv", index=False)
    fase.round(3).to_csv(OUT / "ringkasan_fase.csv", index=False)
    jam.round(3).to_csv(OUT / "ringkasan_jam.csv", index=False)

    total = len(d) * INTERVAL / 60
    kerja = d[d["ket"] == "kerja"]
    top3 = stops.nlargest(3, "durasi_menit")["durasi_menit"].sum()
    print(f"Total menit          : {total:.1f}")
    print(f"Waktu bergerak       : {d['bergerak'].mean() * 100:.1f}%")
    print(f"Bergerak saat kerja  : {kerja['bergerak'].mean() * 100:.1f}%")
    print(f"Total jarak          : {d['jarak_m'].sum() / 1000:.2f} km")
    print(f"Jumlah perjalanan    : {len(trips)}")
    print(f"Titik berhenti       : {len(stops)}")
    print(f"3 titik terlama      : {top3:.0f} menit = {top3 / total * 100:.1f}%")


if __name__ == "__main__":
    main()
