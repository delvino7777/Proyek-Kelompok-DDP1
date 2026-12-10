# Spesifikasi Teknis SIGAP
*Simulasi Gerai dan Analisis Peluang*. Versi 1.1, 25 November 2026.

Dokumen ini adalah acuan utama pembuatan produk. Kalau ada yang tidak jelas atau ternyata tidak masuk akal saat dikerjakan, ubah dokumen ini dulu (dan kabari tim), baru ubah kodenya.

> **Catatan akhir (10 Desember 2026):** format data (bagian 4) dan model perhitungan (bagian 5) masih sama dengan aplikasi. Struktur kode dan tampilan (bagian 6 dan 7) berubah saat aplikasi dibangun: tampilan dipecah ke folder `halaman/`, uji skenario dan sensitivitas pindah ke `sigap/skenario.py`, dan pengaturan asumsi ada di panel atas, bukan sidebar. Struktur terbaru ada di README.

---

## 1. Ringkasan

SIGAP membantu pemilik usaha kuliner yang sudah punya satu outlet untuk menilai apakah membuka **cabang baru** layak. Pengguna memasukkan data usaha yang sudah berjalan. SIGAP lalu menyimulasikan ribuan kemungkinan kondisi cabang baru selama 24 bulan dengan metode **Monte Carlo** dan menampilkan:

- peluang cabang balik modal dalam 24 bulan,
- perkiraan bulan balik modal,
- kondisi kas di skenario buruk, tengah, dan baik,
- kesimpulan: **Layak / Pikir ulang / Belum layak**.

**Ide inti Monte Carlo:** ada hal yang tidak pasti, yaitu berapa porsi terjual di cabang baru dan berapa harga bahan baku nanti. Hal-hal itu tidak ditebak satu angka, tapi diacak berulang kali (misalnya 10.000 kali) berdasarkan pola data asli. Setiap pengacakan disebut satu **skenario**. Hasil akhirnya adalah statistik dari semua skenario.

---

## 2. Batasan dan Prinsip

- **Bahasa:** Python 3.10 atau lebih baru.
- **Library:** hanya yang ada di `requirements.txt` (numpy, pandas, streamlit, plotly, pytest). Jangan menambah library tanpa diskusi.
- **Kesederhanaan:** kode harus bisa dijelaskan oleh setiap anggota tim (syarat tugas). Kalau ada dua cara, pilih yang lebih mudah dijelaskan.
- **Komentar dan pesan error** ditulis dalam Bahasa Indonesia. **Nama variabel dan fungsi** juga Bahasa Indonesia (contoh: `harga_jual`, `jalankan_simulasi`).
- Semua angka uang dalam **rupiah (int/float)**, berat bahan dalam **gram** di resep, dan harga bahan dalam **rupiah per kg**.
- **Hasil bisa diulang:** simulasi memakai `seed` agar hasil yang sama keluar untuk input yang sama.

---

## 3. Alur Pengguna

1. Pengguna membuka aplikasi Streamlit.
2. Pengguna mengunggah file data (atau memakai **data contoh** dengan satu klik):
   - penjualan harian outlet lama,
   - daftar menu dan harga,
   - resep per porsi,
   - riwayat harga bahan,
   - biaya cabang baru.
3. Pengguna mengatur asumsi lewat slider: performa cabang baru dibanding outlet lama (misal 50%–90%), jumlah skenario, dan jangka waktu.
4. Pengguna menekan tombol **Jalankan Simulasi**.
5. Aplikasi menampilkan ringkasan angka, grafik kipas arus kas, histogram kas akhir, dan kesimpulan.
6. (Tambahan) Pengguna mencoba uji skenario, misalnya "harga cabai naik 2x".

---

## 4. Format Data Input

Semua file berupa **CSV** dengan baris pertama sebagai header. Contoh lengkapnya ada di `repo-starter/data/contoh/` (data **sintetis**, bukan data asli). Data asli dari wawancara nanti harus mengikuti format yang sama.

### 4.1 `penjualan_harian.csv`
| kolom | tipe | keterangan |
|---|---|---|
| `tanggal` | tanggal `YYYY-MM-DD` | hari penjualan |
| `menu` | teks | harus ada di `menu.csv` |
| `porsi` | bilangan bulat ≥ 0 | porsi terjual hari itu |

Minimal **14 hari** data; disarankan 30–60 hari.

### 4.2 `menu.csv`
| kolom | tipe | keterangan |
|---|---|---|
| `menu` | teks, unik | nama menu |
| `harga_jual` | angka > 0 | harga jual per porsi (Rp) |
| `biaya_lain_per_porsi` | angka ≥ 0 | kemasan, gas, bumbu kecil yang tidak dihitung di resep (Rp) |

### 4.3 `resep.csv`
| kolom | tipe | keterangan |
|---|---|---|
| `menu` | teks | harus ada di `menu.csv` |
| `bahan` | teks | harus ada di `harga_bahan.csv` |
| `gram_per_porsi` | angka > 0 | berat bahan per porsi |

### 4.4 `harga_bahan.csv`
| kolom | tipe | keterangan |
|---|---|---|
| `tanggal` | tanggal `YYYY-MM-DD` | satu baris per bahan per bulan (pakai tanggal 1) |
| `bahan` | teks | nama bahan, sama persis dengan `resep.csv` |
| `harga_per_kg` | angka > 0 | harga rata-rata bulan itu (Rp/kg) |

Disarankan minimal 12 bulan. Sumber data (Panel Harga Bapanas, PIHPS BI, atau catatan manual) disiapkan tim riset. **Kode tidak boleh bergantung pada sumbernya, cukup pada format ini.**

### 4.5 `biaya_cabang.csv`
| kolom | tipe | keterangan |
|---|---|---|
| `komponen` | teks | nama biaya |
| `jenis` | `modal_awal` atau `bulanan` | modal awal dibayar sekali di bulan 0; bulanan dibayar tiap bulan |
| `nilai` | angka ≥ 0 | Rp |

### 4.6 Validasi wajib
Jika ada masalah, tampilkan pesan yang jelas dalam Bahasa Indonesia (raise `ValueError`), misalnya:
- kolom wajib tidak ada → `"File menu.csv tidak punya kolom 'harga_jual'."`
- menu di penjualan/resep tidak ada di `menu.csv`
- bahan di resep tidak ada di `harga_bahan.csv`
- angka negatif atau kosong
- data penjualan kurang dari 14 hari
- baris ganda (tanggal + menu yang sama muncul dua kali) di penjualan, atau (tanggal + bahan) di harga bahan
- di bulan-bulan harga yang dipakai simulasi (bagian 5.5), ada bahan resep yang harganya tidak tercatat

Jika sebuah menu tidak punya baris pada tanggal tertentu di `penjualan_harian.csv`, porsinya dianggap **0** pada hari itu.

### 4.7 Data asli dan privasi
- Data asli dari wawancara disimpan di folder `data/asli/`. Folder ini **tidak ikut diunggah ke GitHub** (sudah ada di `.gitignore`), karena repo nantinya Public.
- Pakai nama samaran untuk usahanya, misalnya "Warung A". Jangan mencantumkan nama pemilik, alamat, atau nomor telepon di file data mana pun.
- Link sesi AI akan dikumpulkan ke dosen. Jangan menempelkan identitas pemilik usaha, password, atau token apa pun ke sesi AI.

---

## 5. Model Perhitungan

### 5.1 Notasi
- `N` = jumlah skenario (default 10.000)
- `B` = jumlah bulan simulasi (default 24)
- `M` = jumlah menu, `K` = jumlah bahan
- `HARI_PER_BULAN` = 30

### 5.2 Rumus dasar (per skenario, per bulan)

```
biaya_bahan_per_porsi[menu] = Σ_bahan (gram_per_porsi / 1000) × harga_per_kg[bahan]
margin_per_porsi[menu]      = harga_jual − biaya_bahan_per_porsi − biaya_lain_per_porsi
laba_bulan                  = Σ_menu porsi_bulan[menu] × margin_per_porsi[menu] − total_biaya_bulanan
kas[bulan]                  = −total_modal_awal + Σ laba dari bulan 1 sampai bulan itu
```

### 5.3 Ketidakpastian 1: performa cabang baru
Cabang baru belum punya data, jadi diasumsikan menjual **sekian persen** dari outlet lama.
- Untuk setiap skenario, ambil satu angka `faktor ~ Uniform(faktor_min, faktor_max)`. Default 0,5–0,9; bisa diatur pengguna.
- Faktor ini **tetap sama selama seluruh periode simulasi** dalam satu skenario (mewakili "lokasinya memang ramai atau sepi").

### 5.4 Ketidakpastian 2: penjualan harian (bootstrap)
Supaya tidak perlu mengasumsikan bentuk distribusi, penjualan diambil dari **data asli secara acak dengan pengembalian** (bootstrap):
- Untuk setiap skenario dan setiap bulan, ambil acak 30 **hari** dari data penjualan historis (satu hari = porsi semua menu pada tanggal itu, supaya pola "hari ramai semua menu laris" tetap terjaga).
- `porsi_bulan[menu] = jumlah porsi menu itu pada 30 hari terpilih × faktor`.
- **Catatan memori:** jangan membuat array `(N, B, 30, M)` sekaligus karena bisa ratusan MB. Cukup perulangan 30 kali (satu per "hari terpilih") yang tiap putarannya menambahkan array `(N, B, M)`. Perulangan kecil seperti ini boleh, karena tetap tervektorisasi di dimensi skenario dan bulan.

### 5.5 Ketidakpastian 3: harga bahan (bootstrap harga bulanan)
- Ambil **12 bulan terakhir** dari `harga_bahan.csv` (atau semua bulan yang ada jika kurang dari 12).
- Setiap bulan simulasi, pilih acak **satu bulan historis**, lalu pakai harga **semua bahan** di bulan itu. Memakai bulan yang sama untuk semua bahan menjaga pola "bahan-bahan mahal bersamaan".
- Dengan cara ini, bulan "cabai mahal" seperti Agustus 2026 tetap punya peluang muncul, tapi harga tidak bisa melonjak di luar batas yang pernah terjadi.
- Jika riwayat harga hanya 1 bulan, harga dianggap **tetap** dan aplikasi menampilkan peringatan.
- *Kenapa tidak memakai "perubahan harga bulanan yang dikalikan terus-menerus"?* Sudah dicoba di prototipe: setelah 24 bulan, harga cabai bisa membengkak berkali-kali lipat dan hasilnya tidak masuk akal.

### 5.6 Implementasi dengan NumPy (vektorisasi)
Simulasi harus memakai array NumPy, bukan perulangan `for` per skenario. Bentuk array utama:

| array | shape | isi |
|---|---|---|
| `faktor` | `(N, 1)` | performa cabang per skenario |
| `porsi` | `(N, B, M)` | porsi per menu per bulan |
| `harga` | `(N, B, K)` | harga bahan per bulan (Rp/kg) |
| `resep` | `(M, K)` | kg bahan per porsi (gram / 1000) |
| `biaya_bahan` | `(N, B, M)` | `harga @ resep.T` |
| `laba` | `(N, B)` | laba per bulan |
| `kas` | `(N, B)` | `-modal + cumsum(laba, axis=1)` |

Gunakan `rng = np.random.default_rng(seed)` dan kirim `rng` ke setiap fungsi yang mengacak.
Perkiraan memori untuk N=10.000, B=24, M=10: sekitar 20 MB per array, jadi aman.

### 5.7 Statistik hasil
| nama | definisi |
|---|---|
| `bulan_balik_modal` | per skenario: bulan pertama `kas ≥ 0` (1 sampai `n_bulan`), atau kosong jika tidak pernah |
| `peluang_balik_modal` | persentase skenario yang punya `bulan_balik_modal` |
| `median_bulan_balik_modal` | median `bulan_balik_modal` dari skenario yang balik modal |
| `kas_akhir_p5 / p50 / p95` | persentil ke-5, 50, 95 dari kas di bulan terakhir |
| `pita_kas` | persentil 5, 25, 50, 75, 95 dari kas **di setiap bulan** (untuk grafik kipas) |

### 5.8 Kesimpulan
Ambang batas disimpan sebagai konstanta di satu tempat supaya mudah diubah:
- **Layak**: `peluang_balik_modal ≥ 70%`
- **Pikir ulang**: `40% ≤ peluang_balik_modal < 70%`
- **Belum layak**: `peluang_balik_modal < 40%`

Peluang dihitung untuk jangka waktu yang dipilih pengguna (`n_bulan`). Kesimpulan disertai satu kalimat penjelas, misalnya: *"Dalam 64% skenario cabang balik modal dalam 24 bulan, umumnya (median) di bulan ke-12."* Pakai kata "median", bukan "rata-rata", karena yang dihitung memang median.

### 5.9 Contoh hitungan manual (untuk mengecek kode)
Pakai data contoh, faktor 0,7, harga bahan tetap di bulan terakhir:
- laba kotor outlet lama ≈ Rp21,4 juta/bulan
- cabang (70%) ≈ Rp15,0 juta − biaya bulanan Rp9,9 juta ≈ **Rp5,1 juta/bulan**
- modal awal Rp60 juta → balik modal sekitar **bulan ke-12**

Dengan faktor 0,5 laba hanya ≈ Rp0,8 juta/bulan (tidak balik modal dalam 24 bulan); dengan faktor 0,9 ≈ Rp9,4 juta/bulan (sekitar bulan ke-7). Jadi data contoh sengaja dibuat "di perbatasan": hasilnya sangat bergantung pada asumsi performa cabang.

### 5.10 Hasil acuan dari prototipe
Rumus di dokumen ini sudah dicoba dengan prototipe kecil (Python biasa, 3.000 skenario, data contoh, 24 bulan, diulang dengan 3 seed berbeda dan hasilnya konsisten). Hasil versi NumPy kalian tidak akan sama persis karena pengacakannya berbeda, tapi seharusnya berada di kisaran ini. Kalau jauh berbeda, kemungkinan ada yang salah di kode.

Kenapa "faktor tetap 0,7" di sini balik modal sekitar bulan ke-10, sedangkan hitungan manual 5.9 sekitar bulan ke-12? Hitungan manual memakai harga **bulan terakhir** (November 2026), yang lebih mahal daripada rata-rata 12 bulan yang diacak di simulasi. Dengan harga rata-rata 12 bulan, laba cabang ≈ Rp6,1 juta/bulan, sehingga balik modal sekitar bulan ke-10. Jadi keduanya konsisten.

| Skenario | Peluang balik modal | Median bulan balik modal | Kas akhir p50 |
|---|---|---|---|
| Normal (faktor 0,5–0,9) | ± 90% | ± 10 | ± Rp84 juta |
| Cabai rawit merah ×2 | ± 76% | ± 11 | ± Rp51 juta |
| Penjualan −30% | ± 33% | ± 17 | ± −Rp28 juta |
| Faktor tetap 0,7 | ± 100% | ± 10 | ± Rp87 juta |

---

## 6. Struktur Kode

```
Proyek-Kelompok-DDP1/
├── app.py                  # aplikasi Streamlit (tampilan saja, tanpa hitungan)
├── sigap/
│   ├── __init__.py
│   ├── model.py            # dataclass: Menu, DataUsaha, AsumsiSimulasi, HasilSimulasi, Ringkasan
│   ├── data_loader.py      # baca + validasi CSV → DataUsaha
│   ├── simulasi.py         # mesin Monte Carlo (NumPy)
│   ├── analisis.py         # statistik, kesimpulan, uji skenario, sensitivitas
│   └── grafik.py           # grafik Plotly
├── data/contoh/            # data contoh sintetis
├── tests/                  # pytest
├── requirements.txt
├── README.md
└── PROMPTING.md            # daftar link sesi AI
```

**Aturan penting:** `app.py` hanya mengurus tampilan. Semua hitungan ada di folder `sigap/` supaya bisa diuji dengan pytest tanpa membuka Streamlit.

### 6.1 Kontrak fungsi (nama dan isi boleh disesuaikan, bentuknya dijaga)

```python
# model.py
@dataclass
class Menu:
    nama: str
    harga_jual: float
    biaya_lain_per_porsi: float
    resep_gram: dict[str, float]        # {nama_bahan: gram_per_porsi}

@dataclass
class DataUsaha:
    menu: list[Menu]
    penjualan_harian: pd.DataFrame      # kolom: tanggal, menu, porsi
    harga_bahan: pd.DataFrame           # kolom: tanggal, bahan, harga_per_kg
    modal_awal: float
    biaya_bulanan: float

@dataclass
class AsumsiSimulasi:
    faktor_min: float = 0.5
    faktor_max: float = 0.9
    n_skenario: int = 10_000
    n_bulan: int = 24
    seed: int = 42
    pengali_harga: dict[str, float] = field(default_factory=dict)   # uji skenario, mis. {"cabai rawit merah": 2.0}
    pengali_penjualan: float = 1.0
    pengali_biaya_bulanan: float = 1.0

@dataclass
class HasilSimulasi:
    kas: np.ndarray                     # (N, B)
    laba: np.ndarray                    # (N, B)

@dataclass
class Ringkasan:
    peluang_balik_modal: float
    median_bulan_balik_modal: float | None
    kas_akhir_p5: float
    kas_akhir_p50: float
    kas_akhir_p95: float
    kesimpulan: str                     # "Layak" / "Pikir ulang" / "Belum layak"
    penjelasan: str

# data_loader.py
# Setiap argumen boleh berupa path file atau objek file hasil st.file_uploader;
# pd.read_csv bisa membaca keduanya.
def muat_data_usaha(penjualan, menu, resep, harga_bahan, biaya_cabang) -> DataUsaha: ...
def muat_data_contoh(folder: str = "data/contoh") -> DataUsaha: ...   # memanggil muat_data_usaha dengan 5 file di folder itu

# simulasi.py
def simulasikan_porsi(data: DataUsaha, asumsi: AsumsiSimulasi, rng) -> np.ndarray: ...   # (N, B, M)
def simulasikan_harga(data: DataUsaha, asumsi: AsumsiSimulasi, rng) -> np.ndarray: ...   # (N, B, K)
def jalankan_simulasi(data: DataUsaha, asumsi: AsumsiSimulasi) -> HasilSimulasi: ...

# analisis.py
def ringkas(hasil: HasilSimulasi) -> Ringkasan: ...
def pita_kas(hasil: HasilSimulasi) -> pd.DataFrame: ...     # bulan, p5, p25, p50, p75, p95
def sensitivitas(data, asumsi) -> pd.DataFrame: ...          # tambahan

# grafik.py
def grafik_kipas(pita: pd.DataFrame) -> go.Figure: ...
def histogram_kas_akhir(hasil: HasilSimulasi) -> go.Figure: ...
```

---

## 7. Tampilan (Streamlit)

**Sidebar:**
- tombol "Pakai data contoh" atau unggah 5 file CSV
- slider performa cabang baru (rentang, 10%–150%, default 50%–90%)
- jumlah skenario (1.000 / 5.000 / 10.000)
- jangka waktu (12 / 24 / 36 bulan)
- tombol **Jalankan Simulasi**

**Halaman utama, urutan dari atas:**
1. Kartu kesimpulan besar (Layak / Pikir ulang / Belum layak) + kalimat penjelas
2. Empat angka ringkas: peluang balik modal, perkiraan bulan balik modal, kas akhir skenario buruk (p5), kas akhir skenario tengah (p50)
3. Grafik kipas kas kumulatif, dengan garis putus-putus di Rp0 berlabel "balik modal"
4. Histogram kas akhir
5. Tabel data yang dipakai (bisa dilipat dengan `st.expander`)
6. (Tambahan) Uji skenario: tombol cepat "Cabai naik 2x", "Penjualan turun 30%", "Biaya bulanan naik 15%". Hasilnya ditampilkan berdampingan dengan hasil normal.
7. (Tambahan) Grafik sensitivitas (tornado)

Pakai `st.cache_data` untuk membaca data supaya aplikasi tidak lambat. Warna dan gaya visual mengikuti panduan dari tim desain.

---

## 8. Fitur Tambahan (kerjakan setelah fitur wajib jalan)

- **Uji skenario:** jalankan simulasi lagi dengan `pengali_harga`, `pengali_penjualan`, atau `pengali_biaya_bulanan`. Pakai **seed yang sama** supaya perbedaannya murni karena skenario.
- **Sensitivitas:** untuk setiap input utama (faktor penjualan, harga bahan, biaya bulanan, modal awal), naikkan dan turunkan 20%, lalu catat perubahan `peluang_balik_modal`. Urutkan dari yang paling berpengaruh dan tampilkan sebagai grafik tornado.
- **Masa ramai bertahap (ramp-up):** penjualan 3 bulan pertama lebih rendah (misal 60%, 75%, 90%).

---

## 9. Pengujian (pytest)

Minimal ada tes berikut:
1. **Hitungan deterministik:** buat data uji kecil yang tidak punya ketidakpastian sama sekali: `faktor_min = faktor_max`, data harga hanya 1 bulan, dan penjualan **14 hari dengan porsi yang sama persis setiap hari**. Dengan data seperti itu, pengacakan apa pun menghasilkan angka yang sama, sehingga `laba` harus sama dengan hitungan manual rumus 5.2 (toleransi kecil). Kalau penjualannya berbeda-beda per hari, tes ini akan gagal karena bootstrap tetap mengacak hari.
2. **Shape array:** `porsi` = (N, B, M), `harga` = (N, B, K), `kas` = (N, B).
3. **Seed:** dua kali `jalankan_simulasi` dengan seed sama menghasilkan array yang identik.
4. **Kesimpulan:** fungsi kesimpulan mengembalikan label yang benar untuk peluang 0,75, 0,55, dan 0,20.
5. **Balik modal:** contoh kecil buatan tangan, misalnya kas `[-10, -5, 2, 8]`, menghasilkan bulan balik modal = 3.
6. **Validasi:** file dengan kolom hilang atau menu tidak dikenal memunculkan `ValueError`.
7. **Arah uji skenario:** dengan seed yang sama, harga cabai ×2 tidak boleh menaikkan `peluang_balik_modal`. Supaya tes ini selalu benar, pengali skenario harus diterapkan **setelah** pengacakan, sehingga urutan angka acak tidak berubah.

Jalankan dengan: `pytest -q`

---

## 10. Definisi "Selesai"

**Produk minimum (wajib ada sebelum 6 Desember):**
- [ ] Aplikasi jalan dengan `streamlit run app.py` memakai data contoh
- [ ] Bisa memakai data asli hasil wawancara (unggah CSV)
- [ ] Simulasi 10.000 skenario selesai dalam waktu kurang dari ~5 detik di laptop biasa
- [ ] Ringkasan, grafik kipas, histogram, dan kesimpulan tampil
- [ ] Semua tes pytest lulus
- [ ] README berisi cara instal, cara pakai, dan penjelasan singkat cara kerja
- [ ] PROMPTING.md berisi link sesi AI semua anggota

**Batasan model yang harus disebut di README dan video:**
- Hasil bergantung pada asumsi performa cabang baru, yang merupakan input paling tidak pasti.
- Belum memperhitungkan pesaing, perbedaan lokasi, musim, inflasi biaya tetap, dan pajak.
- SIGAP adalah alat bantu keputusan, bukan ramalan pasti.
