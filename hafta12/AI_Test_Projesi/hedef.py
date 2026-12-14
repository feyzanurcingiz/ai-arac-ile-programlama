def siparis_tutari_hesapla(birim_fiyat, adet, indirim_orani=0, ucretsiz_kargo_esigi=1000.0, kargo_ucreti=79.90):
    """Birim fiyat, adet ve indirim oranına göre toplam tutarı hesaplar."""
    if not isinstance(birim_fiyat, (int, float)) or isinstance(birim_fiyat, bool) or birim_fiyat <= 0:
        raise ValueError("Birim fiyat pozitif bir sayı olmalıdır.")

    if not isinstance(adet, int) or isinstance(adet, bool) or adet <= 0:
        raise ValueError("Adet pozitif bir tam sayı olmalıdır.")

    if not isinstance(indirim_orani, (int, float)) or isinstance(indirim_orani, bool):
        raise ValueError("İndirim oranı sayısal olmalıdır.")

    if indirim_orani < 0 or indirim_orani > 100:
        raise ValueError("İndirim oranı 0 ile 100 arasında olmalıdır.")

    ara_toplam = birim_fiyat * adet
    indirimli_tutar = ara_toplam * (1 - indirim_orani / 100.0)
    indirimli_tutar = round(indirimli_tutar, 2)

    kargo = 0.0 if indirimli_tutar >= ucretsiz_kargo_esigi else round(kargo_ucreti, 2)
    genel_toplam = round(indirimli_tutar + kargo, 2)

    return {
        "ara_toplam": round(ara_toplam, 2),
        "indirimli_tutar": indirimli_tutar,
        "kargo": kargo,
        "genel_toplam": genel_toplam,
    }