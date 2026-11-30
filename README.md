# SIGAP: Simulasi Gerai dan Analisis Peluang

Aplikasi Python untuk membantu pemilik usaha kuliner menilai kelayakan membuka cabang baru, dengan simulasi Monte Carlo.

Proyek Kelompok 4 (RAI_Kelompok4), Dasar-Dasar Pemrograman 1, Semester Gasal 2026/2027.

| Nama | NPM | GitHub |
|---|---|---|
| Christian Delvino Budiman | 2606748105 | delvino7777 |
| [Nama 2] | [NPM] | [username] |
| [Nama 3] | [NPM] | [username] |

## Latar belakang
Usaha mikro, kecil, dan menengah (UMKM) di bidang kuliner sering mengambil keputusan membuka cabang baru berdasarkan intuisi dan pengalaman, bukan perhitungan yang terukur. Padahal membuka cabang membutuhkan modal awal yang besar dan biaya bulanan yang harus ditanggung sebelum cabang itu menghasilkan laba. Risikonya diperberat oleh dua hal yang sulit ditebak: seberapa ramai cabang baru dibanding outlet lama, dan harga bahan baku yang mudah naik turun, misalnya cabai yang harganya bisa melonjak dalam satu bulan dan langsung menggerus margin. Pemilik usaha biasanya hanya mengandalkan satu perkiraan angka, sehingga tidak tahu seberapa besar peluang rugi jika perkiraannya meleset. Karena itu, proyek ini membangun SIGAP (Simulasi Gerai dan Analisis Peluang), aplikasi Python yang memakai simulasi Monte Carlo untuk menguji ribuan kemungkinan kondisi cabang baru berdasarkan data penjualan, resep, dan riwayat harga bahan dari usaha yang sudah berjalan. Dengan cara ini, pemilik usaha mendapat gambaran peluang balik modal dan kondisi kas di skenario terburuk hingga terbaik, sehingga keputusan ekspansi dapat diambil dengan lebih sadar akan risikonya. SIGAP dimaksudkan sebagai alat bantu keputusan, bukan ramalan pasti.

## Cara instal
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Cara pakai
```bash
streamlit run app.py
```
[Lengkapi: cara memakai data contoh, cara mengunggah data sendiri, cara membaca hasil.]

## Cara kerja
[Lengkapi: alur data dari CSV sampai kesimpulan, dan penjelasan singkat Monte Carlo.]

## Struktur kode
[Lengkapi dari spesifikasi bagian 6.]

## Menjalankan tes
```bash
pytest -q
```

## Data
- `data/contoh/` berisi **data sintetis** untuk pengembangan dan demo, bukan data usaha sungguhan.
- Data asli dari wawancara disimpan di `data/asli/` dan tidak ikut diunggah (lihat `.gitignore`), kecuali pemilik usaha mengizinkan.

## Batasan
- Hasil sangat bergantung pada asumsi performa cabang baru.
- Belum memperhitungkan pesaing, perbedaan lokasi, musim, inflasi biaya tetap, dan pajak.
- SIGAP adalah alat bantu keputusan, bukan ramalan pasti.

## Dokumentasi AI
Lihat [PROMPTING.md](PROMPTING.md).
