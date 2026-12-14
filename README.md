# Diam Bukan Berarti Menganggur
### Visualisasi Pola Mobilitas Harian Pekerja Kebun Berdasarkan Data GPS

Proyek UAS Visualisasi Data. Proyek ini mengolah 2.811 titik GPS dari seorang pekerja kebun di Tabalong selama satu hari kerja, lalu menyajikannya dalam dashboard Tableau dan poster A3. Tujuannya menunjukkan apa yang sebenarnya terjadi di balik titik-titik GPS: kapan pekerja bergerak, ke mana ia pergi, dan berapa lama ia menetap.

![Poster](poster/Poster_VisDAT_final.png)

---

## Problem

Data GPS merekam posisi perangkat, tetapi tidak merekam jenis pekerjaan yang sedang dilakukan. Pekerjaan kebun seperti memupuk dan membersihkan lahan banyak dilakukan di satu tempat, sehingga pekerja yang jarang berpindah bisa terlihat seperti tidak bekerja. Selain itu, data GPS mentah hanya berupa deretan koordinat yang sulit dibaca tanpa diolah dan divisualisasikan.

**Pertanyaan analitik**
1. Ke mana pekerja pergi, dan di mana ia paling lama berhenti?
2. Pada jam berapa pekerja benar-benar berpindah tempat?
3. Apakah jadwal kerja sesuai dengan yang terjadi di lapangan?

## Dataset

| Keterangan | Isi |
|---|---|
| Sumber | Rekaman GPS ponsel seorang pekerja kebun di lingkungan Tabalong |
| Periode | 15 September 2026, pukul 06.36–15.11 WITA (515 menit) |
| Jumlah data | 2.811 pencatatan, interval sekitar 11 detik, tanpa celah waktu |
| Atribut | 10 variabel: `time`, `lat`, `lon`, `elevation`, `accuracy`, `bearing`, `speed`, `satellites`, `provider`, `battery` |
| Kondisi data | Tidak ada nilai kosong, akurasi sekitar 1 meter pada sebagian besar pencatatan |

Data mentah ada di [`data/raw/dataset_visdat_mentah.csv`](data/raw/dataset_visdat_mentah.csv).

**Jadwal kerja yang dipakai**

| Fase | Jam |
|---|---|
| Sebelum jam kerja | sampai 07.00 |
| Kerja pagi | 07.00–10.00 |
| Istirahat sarapan | 10.00–10.30 |
| Kerja lanjutan | 10.30–12.00 |
| Istirahat makan siang dan sholat | 12.00–13.00 |
| Kerja sore | 13.00–14.30 |
| Setelah jam pulang | setelah 14.30 |

## Pengolahan Data

```mermaid
flowchart LR
    A["Data GPS mentah<br>2.811 titik"] --> B["Tambah kolom<br>jadwal kerja"]
    B --> C["Hitung jarak<br>Haversine"]
    C --> D["Tandai bergerak<br>speed minimal 0,5 m per detik"]
    D --> E["Gabungkan menjadi<br>perjalanan"]
    D --> F["Deteksi titik berhenti<br>minimal 5 menit"]
    E --> G["5 berkas CSV"]
    F --> G
    G --> H["Dashboard<br>Tableau"]
```

1. **Kolom jadwal**: setiap pencatatan dicocokkan dengan fase jadwal kerja (`ket`, `jam_lokal`, `urutan_fase`, `fase_jadwal`, `status_gerak`).
2. **Jarak**: jarak antartitik berurutan dihitung dengan rumus Haversine.
3. **Status gerak**: pencatatan dianggap bergerak bila kecepatannya minimal 0,5 m/s.
4. **Perjalanan**: pencatatan bergerak yang hanya dipisahkan jeda diam kurang dari 3 menit digabung menjadi satu perjalanan.
5. **Titik berhenti**: rangkaian diam sekurang-kurangnya 5 menit.

Ambang 0,5 m/s, 3 menit, dan 5 menit adalah parameter yang dipilih penulis. Jumlah perjalanan dan titik berhenti bisa berubah jika ambangnya diubah.

**Hasil pengolahan** (folder [`data/processed/`](data/processed/))

| Berkas | Isi | Baris |
|---|---|---|
| `gps_olahan.csv` | Seluruh pencatatan beserta jarak, kecepatan, kelas kecepatan, dan nomor perjalanan (23 kolom) | 2.811 |
| `perjalanan.csv` | Satu baris per perjalanan: waktu, fase, durasi, jarak, kecepatan, koordinat awal dan akhir | 10 |
| `titik_berhenti.csv` | Satu baris per titik berhenti: lokasi, durasi, fase, dan persen dari total waktu | 9 |
| `ringkasan_fase.csv` | Durasi, menit bergerak, jarak, dan kontribusi jarak per fase jadwal | 7 |
| `ringkasan_jam.csv` | Menit bergerak dan jarak per jam | 10 |

## Tools

| Tools | Kegunaan |
|---|---|
| Google Colab (Python: pandas, NumPy) | Pengolahan data, perhitungan jarak, deteksi perjalanan dan titik berhenti |
| Tableau Public | Dashboard interaktif |
| Canva | Poster |

## Dashboard

🔗 **Dashboard interaktif:** [Tableau Public](https://public.tableau.com/shared/G43FY4N5G?:display_count=n&:origin=viz_share_link)

![Dashboard](screenshots/dashboard.png)

Dashboard berisi lima kartu indikator (KPI), peta rute, peta titik berhenti, grafik kecepatan sepanjang hari dengan latar fase jadwal, diagram jarak per sesi, menit bergerak per jam, jarak per perjalanan, dan tabel lima temuan utama. Filter tersedia untuk memilih perjalanan dan sesi kerja.

File dashboard ada di [`dashboard/`](dashboard/).

## Key Insights

| Indikator | Nilai |
|---|---|
| Waktu bergerak | 51,5 dari 515 menit (10%) |
| Total jarak | 18,0 km, 91% di jam kerja |
| Perjalanan | 8 dengan kendaraan, 2 berjalan kaki |
| Titik berhenti ≥ 5 menit | 9 titik |
| Tiga titik berhenti terlama | 311 menit (60,4% waktu) |

**1. Diam bukan berarti menganggur**
Pekerja hanya bergerak 10% dari waktu pengamatan. Tiga tempat berhenti terlama (115, 108, dan 88 menit) menyerap 60,4% waktu. Pekerjaan kebun dilakukan di satu lokasi, jadi diam lama di sana kemungkinan besar berarti ia sedang bekerja.

**2. Bergerak di jam kerja, lalu menetap**
91% jarak ditempuh saat jam kerja dan terkumpul di tiga sesi. Setelah berpindah, pekerja berhenti lama di satu lokasi. Pada pukul 08, 10, dan 14 tidak ada pergerakan sama sekali.

**3. Satu perjalanan memakan 31% jarak**
Perjalanan pukul 12.57–13.12 menempuh 5,5 km, sedangkan tujuh perjalanan kendaraan lainnya semuanya di bawah 3 km. Lokasi kerja sore ternyata jauh dari lokasi pagi.

**4. Istirahat siang ikut terpakai di jalan**
Dari 60 menit istirahat siang, 5,3 menit (8,9%) dipakai berkendara, kemungkinan menuju tempat istirahat atau lokasi kerja berikutnya.

**5. 26 menit jam kerja habis di perjalanan**
Pekerja tiba 13,8 menit setelah kerja pagi dimulai dan 12,7 menit setelah kerja sore dimulai, total sekitar 26 menit (7,3% jam kerja).

## Recommendation

| Insight | Saran |
|---|---|
| 1 | Lihat juga hasil kerjanya sebelum menilai, jangan hanya dari titik GPS. |
| 2 | Hitung waktu pindah lokasi sebagai bagian dari jam kerja. |
| 3 | Tugaskan lokasi yang berdekatan pada hari yang sama. |
| 4 | Jika lokasi kerja jauh, beri waktu perjalanan agar istirahat tidak terpotong. |
| 5 | Perhitungkan waktu perjalanan agar tiba tepat waktu di lokasi kerja. |

> **Intinya:** nilailah pekerja kebun dari hasil kerjanya, bukan dari seberapa sering titiknya berpindah di peta.

## Keterbatasan

- Data berasal dari satu pekerja selama satu hari, sehingga hasilnya tidak dapat digeneralisasi.
- GPS hanya merekam posisi. Data ini tidak bisa membedakan bekerja, menunggu, atau sudah selesai bekerja.
- Jumlah perjalanan dan titik berhenti bergantung pada ambang yang dipilih.

## Struktur Repositori

```
visdat-mobilitas-pekerja-kebun/
├── data/
│   ├── raw/                  # data GPS mentah
│   └── processed/            # 5 berkas hasil pengolahan (sumber data dashboard)
├── notebook/
│   └── pengolahan_data.ipynb # notebook Google Colab
├── scripts/
│   └── olah_data.py          # versi lokal notebook, tanpa Colab
├── dashboard/                # file Tableau
├── poster/                   # poster A3
├── screenshots/              # tangkapan layar dashboard
├── requirements.txt
└── README.md
```

## Cara Menjalankan

**Di Google Colab:** buka `notebook/pengolahan_data.ipynb`, jalankan sel pertama, lalu unggah `data/raw/dataset_visdat_mentah.csv` saat diminta. Sel kedua menghasilkan `data_olahan.zip` berisi lima berkas CSV.

**Di komputer sendiri:**

```bash
pip install -r requirements.txt
python scripts/olah_data.py
```

Skrip ini membaca data mentah dan menulis ulang kelima berkas di `data/processed/`.

**Membuka dashboard:** buka file di folder `dashboard/` dengan Tableau Desktop atau Tableau Public, atau langsung lihat versi daringnya di tautan Tableau Public di atas.

## Penulis

**Clarissa Dhea Allisya** · NIM 2410817220023
UAS Visualisasi Data

🔗 **Postingan LinkedIn** [LinkedIn]([https://lnkd.in/p/gZxzq8fD])
