"""Tes asap untuk app.py memakai AppTest bawaan Streamlit (tanpa membuka browser)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")


def _buka() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    return at


def test_halaman_awal_tampil_tanpa_error():
    at = _buka()
    assert not at.exception
    assert at.title[0].value.startswith("SIGAP")
    assert at.button(key="jalankan").label == "Jalankan Simulasi"
    assert len(at.metric) == 0                              # belum ada hasil
    assert any("Jalankan Simulasi" in info.value for info in at.info)   # petunjuk awal


def test_jalankan_simulasi_dengan_data_contoh():
    at = _buka()
    at.select_slider(key="n_skenario").set_value(1_000)     # lebih cepat untuk tes
    at.button(key="jalankan").click().run()
    assert not at.exception

    # Kartu kesimpulan: data contoh dengan asumsi bawaan (50%-90%) berstatus "Layak".
    assert len(at.success) == 1
    assert "Layak" in at.success[0].value
    assert "median" in at.success[0].value

    labels = [m.label for m in at.metric]
    assert labels == [
        "Peluang balik modal",
        "Perkiraan bulan balik modal",
        "Kas akhir skenario buruk (p5)",
        "Kas akhir skenario tengah (p50)",
    ]
    assert at.metric[0].value.endswith("%")
    assert at.metric[2].value.endswith("juta")


def test_hasil_tetap_tampil_saat_slider_digeser():
    at = _buka()
    at.select_slider(key="n_skenario").set_value(1_000)
    at.button(key="jalankan").click().run()
    at.slider(key="performa").set_value((60, 80)).run()     # digeser, tombol belum ditekan lagi
    assert not at.exception
    assert len(at.metric) == 4                              # hasil lama masih ada


def test_performa_rendah_menghasilkan_kesimpulan_lain():
    at = _buka()
    at.select_slider(key="n_skenario").set_value(1_000)
    at.slider(key="performa").set_value((30, 40))           # cabang jauh lebih sepi dari outlet lama
    at.button(key="jalankan").click().run()
    assert not at.exception
    assert len(at.success) == 0
    assert len(at.error) == 1                               # "Belum layak"
    assert "Belum layak" in at.error[0].value


def test_unggah_csv_tanpa_file_menampilkan_petunjuk():
    at = _buka()
    at.radio(key="sumber").set_value("Unggah CSV").run()
    assert not at.exception
    assert any("Unggah kelima file CSV" in info.value for info in at.info)
    assert len(at.metric) == 0


def test_uji_skenario_tampil_setelah_simulasi():
    at = _buka()
    at.select_slider(key="n_skenario").set_value(1_000)
    at.button(key="jalankan").click().run()
    at.button(key="uji_skenario").click().run()
    assert not at.exception

    tabel = at.dataframe[0].value                           # tabel uji skenario muncul paling atas
    assert list(tabel["Skenario"]) == ["Normal", "Cabai naik 2x", "Penjualan turun 30%", "Biaya bulanan naik 15%"]
    assert tabel["Peluang balik modal"][0] == at.metric[0].value   # baris Normal = hasil utama
