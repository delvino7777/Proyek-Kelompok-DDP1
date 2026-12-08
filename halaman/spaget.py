"""Grafik "spageti": beberapa contoh perjalanan kas, digambar sebagai SVG.

Dipakai di halaman proses (garis muncul satu per satu) dan di penjelasan cara kerja.
Garisnya diambil dari hasil simulasi asli lewat sigap.analisis.contoh_garis_kas.
"""

import numpy as np

from sigap.grafik import label_juta, langkah_rapi

LEBAR, TINGGI = 1040, 300                # ukuran gambar (satuan viewBox)
KIRI, KANAN, ATAS, BAWAH = 78, 1024, 16, 262  # batas area garis


def svg_spaget(kas_contoh: np.ndarray, balik: np.ndarray, modal_awal: float,
               mulai: float = 0.0, jarak: float = 0.0) -> str:
    """Susun SVG dari kas contoh (jumlah garis x bulan, dalam rupiah).

    mulai dan jarak (detik) mengatur kapan tiap garis mulai digambar:
    garis ke-i mulai pada detik mulai + i * jarak.
    """
    n_garis, n_bulan = kas_contoh.shape
    juta = np.hstack([np.full((n_garis, 1), -modal_awal), kas_contoh]) / 1_000_000   # tambah bulan 0
    paling_bawah = min(juta.min(), 0)
    paling_atas = max(juta.max(), 0)
    langkah = langkah_rapi(paling_atas - paling_bawah, maks_garis=4)
    y_bawah = np.floor(paling_bawah / langkah) * langkah
    y_atas = np.ceil(paling_atas / langkah) * langkah

    def x(bulan):
        return KIRI + (KANAN - KIRI) * bulan / n_bulan

    def y(nilai):
        return BAWAH - (BAWAH - ATAS) * (nilai - y_bawah) / (y_atas - y_bawah)

    bagian = []
    y_modal = y(-modal_awal / 1_000_000)
    # Garis bantu dan label sumbu uang (label yang terlalu dekat dengan label modal dilewati)
    for nilai in np.arange(y_bawah, y_atas + langkah / 2, langkah):
        if round(nilai) == 0:
            continue
        bagian.append(f'<line x1="{KIRI}" x2="{KANAN}" y1="{y(nilai):.1f}" y2="{y(nilai):.1f}" stroke="rgba(10,26,66,.07)"/>')
        if abs(y(nilai) - y_modal) > 14 and abs(y(nilai) - y(0)) > 14:
            bagian.append(f'<text x="{KIRI - 10}" y="{y(nilai) + 4:.1f}" text-anchor="end" font-size="11" fill="#6B7A90">{label_juta(nilai)}</text>')
    # Label minus modal awal di titik awal
    bagian.append(
        f'<text x="{KIRI - 10}" y="{y_modal + 4:.1f}" text-anchor="end" font-size="11" '
        f'fill="#4C5C75">{label_juta(-modal_awal / 1e6)}</text>'
    )
    # Garis-garis skenario: biru jika balik modal, abu jika belum
    for i, (baris, sudah_balik) in enumerate(zip(juta, balik)):
        titik = " ".join(f"{'M' if b == 0 else 'L'}{x(b):.1f} {y(v):.1f}" for b, v in enumerate(baris))
        kelas = ("gs-a" if i % 2 else "gs-b") if sudah_balik else "gs-rugi"
        bagian.append(
            f'<path class="garis-sk {kelas}" pathLength="1" d="{titik}" '
            f'style="animation-delay: {mulai + i * jarak:.2f}s"/>'
        )
    # Garis balik modal (Rp0), di atas garis skenario supaya tetap terlihat
    bagian.append(f'<line class="g-nol" x1="{KIRI}" x2="{KANAN}" y1="{y(0):.1f}" y2="{y(0):.1f}"/>')
    bagian.append(f'<text x="{KIRI - 10}" y="{y(0) + 4:.1f}" text-anchor="end" font-size="11.5" font-weight="600" fill="#7d5f00">Rp0</text>')
    bagian.append(f'<text x="{KIRI + 8}" y="{y(0) - 8:.1f}" font-size="12" font-weight="500" fill="#7d5f00">batas balik modal</text>')
    # Label sumbu bulan
    jarak_bulan = 3 if n_bulan <= 12 else 6
    for bulan in range(0, n_bulan + 1, jarak_bulan):
        teks = "Bulan 0" if bulan == 0 else (f"{bulan} bulan" if bulan == n_bulan else str(bulan))
        jangkar = "start" if bulan == 0 else ("end" if bulan == n_bulan else "middle")
        bagian.append(f'<text x="{x(bulan):.1f}" y="{TINGGI - 12}" text-anchor="{jangkar}" font-size="11" fill="#6B7A90">{teks}</text>')

    n_balik = int(np.sum(balik))
    label = f"Contoh {n_garis} perjalanan kas cabang, {n_balik} di antaranya balik modal dalam {n_bulan} bulan"
    return (
        f'<svg class="spaget" viewBox="0 0 {LEBAR} {TINGGI}" role="img" aria-label="{label}">'
        f'{"".join(bagian)}</svg>'
    )


def keterangan_spaget(modal_awal: float, n_bulan: int) -> str:
    """Kalimat penjelas di bawah grafik spageti."""
    return (
        '<p class="spaget-ket">Setiap garis adalah satu kemungkinan perjalanan kas cabang, dimulai dari '
        f"minus modal awal {label_juta(modal_awal / 1e6).replace(' jt', ' juta')}. "
        '<span class="tanda biru"></span>Garis biru naik melewati garis emas, artinya balik modal dalam '
        f'{n_bulan} bulan. <span class="tanda abu"></span>Garis abu belum.</p>'
    )
