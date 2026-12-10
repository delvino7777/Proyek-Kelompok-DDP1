# SIGAP: Simulasi Gerai dan Analisis Peluang

Aplikasi Python untuk membantu pemilik usaha kuliner menilai kelayakan membuka cabang baru, dengan simulasi Monte Carlo.

Proyek Kelompok 4 (RAI_Kelompok4), Dasar-Dasar Pemrograman 1, Semester Gasal 2026/2027.

**Video demo:** [youtu.be/4BFCowNSSfQ](https://youtu.be/4BFCowNSSfQ)

| Nama | NPM | GitHub | Peran |
|---|---|---|---|
| Priyambada Pratama Putra | 2606888313 | Squere01 | Desain produk dan pengalaman pengguna |
| Rafa Alfarizi | 2606748824 | rafaalfa1909 | Survei dan riset pengguna |
| Christian Delvino Budiman | 2606748105 | delvino7777 | Arsitektur dan mesin simulasi |

## Latar belakang
Usaha mikro, kecil, dan menengah (UMKM) di bidang kuliner sering mengambil keputusan membuka cabang baru berdasarkan intuisi dan pengalaman, bukan perhitungan yang terukur. Padahal membuka cabang membutuhkan modal awal yang besar dan biaya bulanan yang harus ditanggung sebelum cabang itu menghasilkan laba. Risikonya diperberat oleh dua hal yang sulit ditebak: seberapa ramai cabang baru dibanding outlet lama, dan harga bahan baku yang mudah naik turun, misalnya cabai yang harganya bisa melonjak dalam satu bulan dan langsung menggerus margin. Pemilik usaha biasanya hanya mengandalkan satu perkiraan angka, sehingga tidak tahu seberapa besar peluang rugi jika perkiraannya meleset. Karena itu, proyek ini membangun SIGAP (Simulasi Gerai dan Analisis Peluang), aplikasi Python yang memakai simulasi Monte Carlo untuk menguji ribuan kemungkinan kondisi cabang baru berdasarkan data penjualan, resep, dan riwayat harga bahan dari usaha yang sudah berjalan. Dengan cara ini, pemilik usaha mendapat gambaran peluang balik modal dan kondisi kas di skenario terburuk hingga terbaik, sehingga keputusan ekspansi dapat diambil dengan lebih sadar akan risikonya. SIGAP dimaksudkan sebagai alat bantu keputusan, bukan ramalan pasti.

## Cara instal
Butuh Python 3.10 atau lebih baru.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Cara pakai
```bash
streamlit run app.py
```
Aplikasi terbuka di browser. Alurnya tiga langkah, ditandai di bagian atas setiap halaman.

1. **Masukkan data.** Tekan *Mulai sekarang*, lalu pilih salah satu.
   - *Pakai data contoh*: data sintetis warung ayam geprek untuk mencoba aplikasi.
   - *Unggah lima file CSV* milik usahamu sendiri (`penjualan_harian.csv`, `menu.csv`, `resep.csv`, `harga_bahan.csv`, `biaya_cabang.csv`). File bisa diunggah sekaligus atau satu per satu. Formatnya sama dengan file di `data/contoh/` dan dijelaskan di `docs/SPESIFIKASI.md` bagian 4. Setiap kartu file punya tombol *Template* untuk mengunduh contohnya.
   - Kalau ada file yang belum sesuai, *Lihat laporan pemeriksaan* menunjukkan file mana, kolom mana, dan cara memperbaikinya. Cukup unggah ulang file yang ditandai merah.
2. **Atur asumsi** di panel atas, lalu tekan *Jalankan simulasi*.
   - *Performa cabang baru*: perkiraan penjualan cabang baru dibanding outlet lama, misalnya 50%–90%.
   - *Jumlah skenario* (1.000, 5.000, atau 10.000) dan *jangka waktu* (12, 24, atau 36 bulan).
   - Halaman *Data siap* menampilkan ringkasan data outlet lebih dulu supaya bisa dicek sebelum simulasi.
3. **Baca kesimpulan.** Hasilnya dibagi empat tab.
   - *Ringkasan*: kesimpulan **Layak** (peluang balik modal ≥ 70%), **Pikir ulang** (40% sampai di bawah 70%), atau **Belum layak** (< 40%), perkiraan bulan balik modal, grafik kipas kas per bulan, sebaran kas akhir, dan tabel persentil.
   - *Uji skenario*: hasil kalau harga cabai naik 2 kali lipat, penjualan turun 30%, atau biaya bulanan naik 15%.
   - *Faktor berpengaruh*: faktor mana yang paling menentukan peluang balik modal.
   - *Cara kerja*: rumus dan ambang yang dipakai.
   - Kalau asumsi diubah setelah simulasi, hasil lama diberi tanda dan tombol *Jalankan ulang* memperbaruinya. *Unduh ringkasan CSV* menyimpan asumsi, hasil, dan kas per bulan.

## Cara kerja
Masa depan cabang baru tidak pasti. Karena itu SIGAP tidak menghitung satu perkiraan saja, tapi mencoba **10.000 kemungkinan** (simulasi Monte Carlo).

Alur datanya:

1. **Membaca data** (`sigap/data_loader.py`). Kelima CSV dibaca dan dicek: kolom wajib, angka tidak negatif, nama menu dan bahan konsisten. Hasilnya satu objek `DataUsaha`.
2. **Mengacak penjualan** (`sigap/simulasi.py`). Untuk tiap skenario dan tiap bulan, 30 hari diambil acak dari riwayat penjualan (bootstrap). Hasilnya lalu dikali faktor performa cabang baru, yang diacak sekali per skenario dari rentang di panel asumsi.
3. **Mengacak harga bahan.** Tiap bulan simulasi memakai harga dari satu bulan acak dalam 12 bulan terakhir riwayat harga.
4. **Menghitung laba dan kas.**
   - Laba bulanan = jumlah (porsi × margin per menu) − biaya bulanan.
   - Margin = harga jual − biaya bahan − biaya lain.
   - Kas dimulai dari −modal awal, lalu ditambah laba tiap bulan.
   - Semua skenario dihitung sekaligus dengan array NumPy, tanpa perulangan per skenario.
5. **Merangkum** (`sigap/analisis.py`). Hasil 10.000 skenario diringkas jadi peluang balik modal, median bulan balik modal, persentil kas, dan kesimpulan.
6. **Uji skenario** (`sigap/skenario.py`). Simulasi diulang dengan seed yang sama, tapi satu kondisi dibuat lebih buruk. Perbedaan hasilnya murni karena perubahan itu.
7. **Menampilkan** (`app.py`, folder `halaman/`, dan `sigap/grafik.py`). Streamlit menampilkan angka dan grafik Plotly. Halaman tidak menghitung sendiri. Semua angka diambil dari modul di folder `sigap/`.

## Struktur kode
```
app.py                 Pintu masuk: memilih halaman yang tampil (tanpa hitungan)
halaman/
  keadaan.py           Data sesi, unggahan, dan tombol jalankan simulasi
  komponen.py          Potongan tampilan bersama (logo, format angka, latar)
  panel.py             Panel asumsi di bagian atas
  pembuka.py           Halaman pembuka dan lembar cara kerja
  unggah.py            Unggah lima file CSV
  galat.py             Laporan pemeriksaan file yang belum sesuai
  data.py              Ringkasan data outlet sebelum simulasi
  proses.py, spaget.py Animasi saat simulasi berjalan
  hasil.py             Halaman hasil dan tab Ringkasan
  uji.py, faktor.py    Tab Uji skenario dan Faktor berpengaruh
  cara.py, panduan.py  Tab Cara kerja dan halaman panduan
sigap/
  model.py             Dataclass: Menu, DataUsaha, AsumsiSimulasi, HasilSimulasi, Ringkasan
  data_loader.py       Membaca dan memvalidasi 5 file CSV
  simulasi.py          Mesin Monte Carlo (porsi, harga, laba, kas)
  analisis.py          Statistik hasil dan kesimpulan
  skenario.py          Uji skenario (cabai naik, penjualan turun, biaya naik)
  grafik.py            Grafik kipas, histogram, penjualan, format rupiah dan persen
assets/gaya.css        Desain tampilan
assets/ikon.svg        Ikon tab browser
static/foto/           Foto latar halaman pembuka
static/logo-umkm/      Logo UMKM peserta riset yang mengizinkan logonya ditampilkan
data/contoh/           Data sintetis untuk demo
cek_tahap2.py          Skrip pembanding hasil simulasi dengan hitungan manual (SPESIFIKASI bagian 5.9)
docs/SPESIFIKASI.md    Spesifikasi teknis awal (rencana sebelum aplikasi dibangun)
docs/riset-ux/         Riset UX: keputusan desain dan alasannya (PDF)
tests/                 Tes pytest untuk setiap modul
```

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

## Kredit
- Foto latar di halaman pembuka diambil dari sumber publik di internet, salah satunya Freepik (Image by Freepik). Foto hanya dipakai untuk tugas kuliah, bukan untuk tujuan komersial.
- Logo UMKM di halaman pembuka dipakai atas izin pemiliknya yang diberikan lewat survei riset SIGAP. Bagian logo yang memuat kontak sudah dihapus.

## Riset UX
Alasan di balik keputusan desain SIGAP, persona, peta perjalanan pengguna, dan rencana uji dengan pemilik UMKM ada di [docs/riset-ux/Riset-UX-SIGAP.pdf](docs/riset-ux/Riset-UX-SIGAP.pdf).

## Dokumentasi AI
Lihat [PROMPTING.md](PROMPTING.md).
