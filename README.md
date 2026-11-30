# SIGAP: Simulasi Gerai dan Analisis Peluang

Aplikasi Python untuk membantu pemilik usaha kuliner menilai kelayakan membuka cabang baru, dengan simulasi Monte Carlo.

Proyek Kelompok 4 (RAI_Kelompok4), Dasar-Dasar Pemrograman 1, Semester Gasal 2026/2027.

| Nama | NPM | GitHub |
|---|---|---|
| [Nama 1] | [NPM] | [username] |
| [Nama 2] | [NPM] | [username] |
| [Nama 3] | [NPM] | [username] |

## Latar belakang
[Ringkasan 1 paragraf dari dokumen rencana.]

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
