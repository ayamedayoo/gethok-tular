# Pemanfaatan API MAGMA

Ringkasan untuk juri. Detail teknis: PRD Bagian 9 dan Lampiran A.

- Hanya backend yang memanggil API MAGMA; token disimpan dan dipakai ulang (login ≤ 1×/jam).
- Semua respons di-cache; polling minimum 2 menit; anggaran ≈ 3.260 panggilan/hari (65% dari batas 5.000).
- Endpoint dipakai: status & daftar gunung api, VAR, VEN, VONA, gempa & tsunami, gerakan tanah, laporan khusus, dashboard geohazard, wilayah administratif, `my-location`, feed CAP (dan Visual untuk fitur bonus).
- Layer WMS resmi `pmbgi:*` (KRB gunung api, zona rekomendasi, ZKGT, KRB gempa, KRB tsunami, potensi tsunami, prakiraan gerakan tanah bulanan): GetMap/GetLegendGraphic dari frontend dengan batas zoom; GetFeatureInfo `pmbgi:ga_rek` lewat backend (satu panggilan per gunung, cache 24 jam) untuk poligon zona rekomendasi yang dipakai rute. Tanpa tarik tile massal.
- Data ditampilkan verbatim dengan atribusi "MAGMA Indonesia, PVMBG", waktu pembaruan, dan keterangan bukan kanal resmi.
