import unittest
from hedef import siparis_tutari_hesapla

class TestSiparisTutariHesapla(unittest.TestCase):
    def test_normal_durum(self):
        sonuc = siparis_tutari_hesapla(100.0, 5, indirim_orani=10)
        self.assertEqual(sonuc["ara_toplam"], 500.0)
        self.assertEqual(sonuc["indirimli_tutar"], 450.0)
        self.assertEqual(sonuc["kargo"], 79.90)
        self.assertEqual(sonuc["genel_toplam"], 529.90)

    def test_indirim_yok_sifir_yuzde(self):
        sonuc = siparis_tutari_hesapla(200.0, 6, indirim_orani=0)
        self.assertEqual(sonuc["ara_toplam"], 1200.0)
        self.assertEqual(sonuc["indirimli_tutar"], 1200.0)
        self.assertEqual(sonuc["kargo"], 0.0)
        self.assertEqual(sonuc["genel_toplam"], 1200.0)

    def test_tam_indirim_yuzde_yuz(self):
        sonuc = siparis_tutari_hesapla(150.0, 4, indirim_orani=100)
        self.assertEqual(sonuc["ara_toplam"], 600.0)
        self.assertEqual(sonuc["indirimli_tutar"], 0.0)
        self.assertEqual(sonuc["kargo"], 79.90)
        self.assertEqual(sonuc["genel_toplam"], 79.90)

    def test_esik_degeri_tam_sinir(self):
        sonuc = siparis_tutari_hesapla(500.0, 2, indirim_orani=0, ucretsiz_kargo_esigi=1000.0)
        self.assertEqual(sonuc["indirimli_tutar"], 1000.0)
        self.assertEqual(sonuc["kargo"], 0.0)
        self.assertEqual(sonuc["genel_toplam"], 1000.0)

    def test_hatali_birim_fiyat(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(-10.0, 2)
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(0, 2)
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla("100", 2)
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(True, 2)

    def test_gecersiz_indirim_orani(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(100.0, 2, indirim_orani=-0.1)
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(100.0, 2, indirim_orani=100.1)
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(100.0, 2, indirim_orani="10")
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(100.0, 2, indirim_orani=False)

    def test_ondalikli_degerler(self):
        sonuc = siparis_tutari_hesapla(33.33, 3, indirim_orani=15.5)
        self.assertEqual(sonuc["ara_toplam"], 99.99)
        self.assertEqual(sonuc["indirimli_tutar"], 84.49)
        self.assertEqual(sonuc["kargo"], 79.90)
        self.assertEqual(sonuc["genel_toplam"], 164.39)

    def test_buyuk_degerler(self):
        sonuc = siparis_tutari_hesapla(999999.99, 10, indirim_orani=5)
        self.assertEqual(sonuc["ara_toplam"], 9999999.90)
        self.assertEqual(sonuc["indirimli_tutar"], 9499999.91)
        self.assertEqual(sonuc["kargo"], 0.0)
        self.assertEqual(sonuc["genel_toplam"], 9499999.91)

    def test_hatali_adet(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(100.0, 0)
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(100.0, -5)
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(100.0, 2.5)
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(100.0, "2")
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(100.0, True)

if __name__ == "__main__":
    unittest.main()
