# NeuroDrive_Survey (Bahasa Indonesia)

Kode, data, dan uji reproduksi untuk naskah **NeuroDrive: A Multilayer Perceptron Framework for Two-Stage Calibration of VISSIM Wiedemann 74 Parameters at a Motorcycle-Dominated Signalized Intersection** (kalibrasi berbasis survei lapangan di Simpang Charitas, Palembang; dikirim ke International Journal of Technology). English: [README.md](README.md).

Sebuah multilayer perceptron satu lapis tersembunyi berisi delapan neuron (14-8-1) menggantikan VISSIM 8 selama sepuluh parameter Wiedemann 74 (P1-P10) dicari. Tahap A mencari kesepuluh parameter pada jaringan; Tahap B mengunci jarak pandang depan minimum P3 pada 10 m dari sapuan langsung di VISSIM, lalu mencari sembilan parameter lain. Set akhir (hb81a) memberi galat total volume lepas -2,75 % dan GEH < 5 pada 11 dari 12 gerakan.

## Mulai dari sini

```
pip install -r requirements.txt
python scripts/run_all.py          # sekitar 3 menit: langkah 1, 5, 8, 10, 11, 13, 14 dan 8 uji
```

| Anda ingin | Buka |
|---|---|
| Melihat fungsi, skrip, dan berkas tiap dari 14 langkah pada Gambar 1 | [docs/WORKFLOW_MAP.md](docs/WORKFLOW_MAP.md) |
| Menemukan berkas di balik tabel atau gambar naskah dan suplemen | [docs/REVIEWER_GUIDE.md](docs/REVIEWER_GUIDE.md) |
| Arti tiap kolom data | [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) |
| Apa yang dapat direproduksi persis, apa yang tidak, dan sebabnya | [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) |
| Daftar berkas dan SHA-256 | [MANIFEST.csv](MANIFEST.csv) |

Dokumen dalam `docs/` berbahasa Inggris. Struktur folder mengikuti alur penelitian: `data/01_survey` (langkah 1), `data/04_vissim_runs` (langkah 4-5, 12-14), `neurodrive/` (kode, satu modul per langkah), `scripts/` (satu skrip per langkah), `tests/`, `results/`, `docs/`, `reference/` (berkas tunggal `neurodrive.py` pada suplemen), `vissim_interface/` (kode COM VISSIM, hanya rujukan).

Langkah 2, 3, 4, dan 12 (jaringan VISSIM, titik desain, simulasi) butuh VISSIM 8 di Windows; keluarannya ada di `data/04_vissim_runs/`. Berkas jaringan VISSIM tidak disertakan.

Catatan: melatih ulang jaringan menghasilkan bobot yang setara secara statistik tetapi tidak identik bit demi bit (L-BFGS berhenti pada batas iterasi). Skrip 10, 11, dan 14 memakai bobot arsip `results/weights/MLP_weights_14-8-1_Charitas.xlsx` secara bawaan; tambahkan `--retrain` untuk melatih dari data. Rincian dan keterbatasan data (baris survei bertanda, pertanyaan surveyor belum terjawab, kendaraan berat tidak dimodelkan) ada di `docs/REPRODUCIBILITY.md`.

Lisensi: kode MIT (`LICENSE`); data, hasil, dan dokumentasi CC BY 4.0 (`LICENSE-DATA.md`).
