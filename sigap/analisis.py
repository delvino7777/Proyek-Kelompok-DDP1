"""Statistik hasil simulasi dan kesimpulan (bagian 5.7 dan 5.8)."""

import numpy as np
import pandas as pd

from sigap.model import DataUsaha, HasilSimulasi, Ringkasan

# Ambang batas kesimpulan (bagian 5.8). Peluang berupa pecahan 0-1 (0,70 = 70%).
# Cukup ubah dua angka ini kalau ambangnya ingin diganti.
AMBANG_LAYAK = 0.70
AMBANG_PIKIR_ULANG = 0.40


def hitung_bulan_balik_modal(kas: np.ndarray) -> np.ndarray:
    """Bulan pertama (1 sampai B) saat kas >= 0, per skenario.

    kas berbentuk (N, B). Hasil berbentuk (N,). Skenario yang tidak pernah
    balik modal diberi nilai NaN ("bukan angka") sebagai tanda kosong.
    """
    sudah_balik = kas >= 0                           # (N, B) berisi True/False
    bulan_pertama = sudah_balik.argmax(axis=1) + 1   # posisi True pertama, dihitung dari 1
    return np.where(sudah_balik.any(axis=1), bulan_pertama, np.nan)


def tentukan_kesimpulan(peluang: float) -> str:
    """Ubah peluang balik modal (pecahan 0-1) menjadi label kesimpulan."""
    if peluang >= AMBANG_LAYAK:
        return "Layak"
    if peluang >= AMBANG_PIKIR_ULANG:
        return "Pikir ulang"
    return "Belum layak"


def _persen_ke_bawah(peluang: float) -> int:
    """Peluang dalam persen, dibulatkan ke bawah (69,96% ditulis 69%, bukan 70%).

    Dengan begitu angka yang tampil tidak bertentangan dengan ambang kesimpulan.
    Angka kecil 1e-9 menjaga agar 0,57 * 100 = 56,99999... tetap terbaca 57.
    """
    return int(np.floor(peluang * 100 + 1e-9))


def format_bulan(bulan: float) -> str:
    """Tulis nomor bulan: 12.0 menjadi '12', 10.5 menjadi '10,5'."""
    if float(bulan).is_integer():
        return str(int(bulan))
    return f"{bulan:.1f}".replace(".", ",")


def _susun_penjelasan(peluang: float, median_bulan: float | None, n_bulan: int) -> str:
    """Satu kalimat penjelas untuk kesimpulan."""
    if median_bulan is None:
        return f"Tidak ada skenario yang balik modal dalam {n_bulan} bulan."
    return (
        f"Dalam {_persen_ke_bawah(peluang)}% skenario cabang balik modal dalam "
        f"{n_bulan} bulan, umumnya (median) di bulan ke-{format_bulan(median_bulan)}."
    )


def ringkas(hasil: HasilSimulasi) -> Ringkasan:
    """Hitung statistik utama dari seluruh skenario."""
    kas = hasil.kas                                   # (N, B)
    n_bulan = kas.shape[1]

    bulan_balik_modal = hitung_bulan_balik_modal(kas)  # (N,), NaN jika tidak pernah
    balik_modal = ~np.isnan(bulan_balik_modal)
    peluang = float(balik_modal.mean())               # rata-rata True/False = pecahan skenario
    if balik_modal.any():
        median_bulan = float(np.median(bulan_balik_modal[balik_modal]))
    else:
        median_bulan = None

    p5, p50, p95 = np.percentile(kas[:, -1], [5, 50, 95])   # kas di bulan terakhir
    return Ringkasan(
        peluang_balik_modal=peluang,
        median_bulan_balik_modal=median_bulan,
        kas_akhir_p5=float(p5),
        kas_akhir_p50=float(p50),
        kas_akhir_p95=float(p95),
        kesimpulan=tentukan_kesimpulan(peluang),
        penjelasan=_susun_penjelasan(peluang, median_bulan, n_bulan),
    )


def pita_kas(hasil: HasilSimulasi) -> pd.DataFrame:
    """Persentil 5, 25, 50, 75, 95 dari kas di setiap bulan (untuk grafik kipas).

    Kolom: bulan, p5, p25, p50, p75, p95. Satu baris per bulan (1 sampai B).
    """
    persentil = np.percentile(hasil.kas, [5, 25, 50, 75, 95], axis=0)   # (5, B)
    n_bulan = hasil.kas.shape[1]
    return pd.DataFrame(
        {
            "bulan": np.arange(1, n_bulan + 1),
            "p5": persentil[0],
            "p25": persentil[1],
            "p50": persentil[2],
            "p75": persentil[3],
            "p95": persentil[4],
        }
    )


# ---------------------------------------------------------------------------
# Untuk tampilan: ringkasan data outlet lama dan contoh garis kas
# ---------------------------------------------------------------------------

HARI_PER_BULAN = 30
BULAN_HARGA_DIPAKAI = 12


def ringkasan_data_usaha(data: DataUsaha) -> dict:
    """Angka dasar dari data outlet lama, untuk halaman "Data siap".

    Biaya bahan per porsi memakai harga rata-rata 12 bulan terakhir, sama dengan
    rentang harga yang diacak oleh simulasi.
    """
    penjualan = data.penjualan_harian
    porsi_per_hari = penjualan.groupby("tanggal")["porsi"].sum().sort_index()
    n_hari = len(porsi_per_hari)

    harga_jual = {menu.nama: menu.harga_jual for menu in data.menu}
    omzet = penjualan["porsi"] * penjualan["menu"].map(harga_jual)
    omzet_per_hari = omzet.groupby(penjualan["tanggal"]).sum()

    harga_rata = (
        data.harga_bahan.pivot_table(index="tanggal", columns="bahan", values="harga_per_kg", aggfunc="mean")
        .sort_index()
        .tail(BULAN_HARGA_DIPAKAI)
        .mean()
    )
    baris = []
    for menu in data.menu:
        biaya_bahan = sum(gram / 1000 * harga_rata[bahan] for bahan, gram in menu.resep_gram.items())
        terjual = penjualan.loc[penjualan["menu"] == menu.nama, "porsi"].sum() / n_hari
        baris.append(
            {
                "Menu": menu.nama,
                "Harga jual": menu.harga_jual,
                "Biaya bahan": biaya_bahan,
                "Biaya lain": menu.biaya_lain_per_porsi,
                "Laba per porsi": menu.harga_jual - biaya_bahan - menu.biaya_lain_per_porsi,
                "Terjual per hari": terjual,
            }
        )
    tabel_menu = pd.DataFrame(baris)
    laba_kotor = float((tabel_menu["Laba per porsi"] * tabel_menu["Terjual per hari"]).sum() * HARI_PER_BULAN)

    return {
        "porsi_per_hari": porsi_per_hari,             # Series: tanggal -> total porsi
        "rata_porsi": float(porsi_per_hari.mean()),
        "porsi_terendah": int(porsi_per_hari.min()),
        "porsi_tertinggi": int(porsi_per_hari.max()),
        "n_hari": n_hari,
        "omzet_per_bulan": float(omzet_per_hari.mean() * HARI_PER_BULAN),
        "n_menu": len(data.menu),
        "n_bahan": int(harga_rata.size),
        "n_bulan_harga": int(data.harga_bahan["tanggal"].nunique()),
        "tabel_menu": tabel_menu,
        "laba_kotor_per_bulan": laba_kotor,
    }


def contoh_garis_kas(hasil: HasilSimulasi, jumlah: int = 30, seed: int = 7) -> tuple[np.ndarray, np.ndarray]:
    """Ambil beberapa skenario sebagai contoh garis kas untuk grafik proses.

    Contoh diambil sebanding dengan hasil: kalau 90% skenario balik modal, sekitar
    90% garis contoh juga balik modal. Jadi grafik contoh tidak bertentangan dengan
    peluang yang tampil di halaman hasil.
    Hasilnya (kas contoh berbentuk (jumlah, B), dan True/False balik modal per garis).
    """
    kas = hasil.kas
    balik = (kas >= 0).any(axis=1)
    jumlah = min(jumlah, len(kas))
    n_balik = int(round(jumlah * balik.mean()))
    rng = np.random.default_rng(seed)
    pilih_balik = rng.choice(np.flatnonzero(balik), size=min(n_balik, balik.sum()), replace=False)
    pilih_rugi = rng.choice(np.flatnonzero(~balik), size=min(jumlah - len(pilih_balik), (~balik).sum()), replace=False)
    nomor = np.concatenate([pilih_balik, pilih_rugi])
    rng.shuffle(nomor)                                  # urutan acak supaya biru dan abu berselang
    return kas[nomor], balik[nomor]
