"""Modul edukasi warga (ruang lingkup 2.3: edukasi dan literasi kebencanaan).

Isi bersifat ringkasan umum untuk belajar, bukan peringatan. Status dan rekomendasi yang berlaku
selalu yang diterbitkan PVMBG lewat MAGMA; respons menautkan ke sana.
Latihan rute memakai zona FIKTIF berbentuk lingkaran dan tidak menyentuh zona kerja BPBD.
"""
from __future__ import annotations

from app.evac import geo

LABEL_LATIHAN = "LATIHAN — zona fiktif, bukan zona resmi. Ikuti rekomendasi PVMBG dan arahan BPBD."
RUJUKAN_STATUS = "https://magma.esdm.go.id/v1/gunung-api/tingkat-aktivitas"

TINGKAT = [
    {
        "level": 1, "status": "Normal",
        "arti": "Pengamatan visual dan instrumental tidak menunjukkan peningkatan aktivitas yang berarti.",
        "yang_dilakukan": [
            "Beraktivitas seperti biasa dan patuhi larangan di sekitar kawah bila ada.",
            "Kenali jalur evakuasi dan titik kumpul di desa.",
            "Siapkan tas siaga dan simpan nomor penting.",
        ],
    },
    {
        "level": 2, "status": "Waspada",
        "arti": "Ada peningkatan aktivitas di atas normal yang terpantau lewat pengamatan.",
        "yang_dilakukan": [
            "Ikuti kabar resmi PVMBG dan pemerintah daerah.",
            "Jangan masuk ke radius yang dilarang dalam rekomendasi resmi.",
            "Periksa tas siaga dan rencana keluarga.",
        ],
    },
    {
        "level": 3, "status": "Siaga",
        "arti": "Peningkatan aktivitas makin nyata dan dapat berlanjut ke erupsi.",
        "yang_dilakukan": [
            "Patuhi radius dan sektor bahaya dalam rekomendasi resmi.",
            "Siapkan evakuasi, terutama lansia, anak, ibu hamil, dan penyandang disabilitas.",
            "Simak pengumuman desa dan BPBD.",
        ],
    },
    {
        "level": 4, "status": "Awas",
        "arti": "Erupsi sedang terjadi atau diperkirakan segera terjadi.",
        "yang_dilakukan": [
            "Segera evakuasi sesuai perintah BPBD ke tempat pengungsian di luar zona bahaya.",
            "Jangan kembali ke zona bahaya sebelum ada izin petugas.",
            "Gunakan masker dan lindungi mata dari abu.",
        ],
    },
]

TAS_SIAGA = [
    {"item": "Dokumen penting (KTP, KK, ijazah, surat tanah) dalam plastik kedap air", "wajib": True},
    {"item": "Air minum dan makanan siap santap untuk ±3 hari", "wajib": True},
    {"item": "Obat pribadi dan kotak P3K", "wajib": True},
    {"item": "Masker (lebih baik N95) dan kacamata pelindung dari abu", "wajib": True},
    {"item": "Senter, baterai cadangan, dan pengisi daya/power bank", "wajib": True},
    {"item": "Pakaian ganti, selimut, dan jas hujan", "wajib": True},
    {"item": "Uang tunai secukupnya", "wajib": True},
    {"item": "Peluit untuk memberi tanda", "wajib": False},
    {"item": "Radio kecil bertenaga baterai", "wajib": False},
    {"item": "Perlengkapan bayi, lansia, atau penyandang disabilitas bila ada", "wajib": False},
    {"item": "Alat mandi dan pembalut", "wajib": False},
]

KUIS = [
    {
        "tanya": "Siapa yang berwenang menetapkan status gunung api?",
        "pilihan": ["PVMBG (Badan Geologi)", "Aplikasi di HP", "Kepala desa"],
        "jawaban": 0,
        "penjelasan": "Status ditetapkan PVMBG. Gethok Tular hanya meneruskan kabar resmi dari MAGMA.",
    },
    {
        "tanya": "Status naik ke Siaga. Apa langkah pertama?",
        "pilihan": ["Menunggu sampai erupsi", "Patuhi radius bahaya dan siapkan evakuasi", "Naik melihat kawah"],
        "jawaban": 1,
        "penjelasan": "Pada Siaga, patuhi radius dalam rekomendasi resmi dan siapkan evakuasi keluarga.",
    },
    {
        "tanya": "Menerima pesan berantai tentang status gunung. Bagaimana memastikan keasliannya?",
        "pilihan": ["Langsung diteruskan", "Cek di halaman Cek Keaslian atau MAGMA", "Percaya bila banyak yang kirim"],
        "jawaban": 1,
        "penjelasan": "Kabar Gethok Tular bertanda tangan digital dan bisa dicek di halaman /cek.",
    },
]

RADIUS_LATIHAN_KM = {"min": 2.0, "max": 15.0, "default": 7.0}


def konten() -> dict:
    return {
        "label": "Materi belajar, bukan peringatan. Status yang berlaku selalu dari PVMBG.",
        "tingkat_aktivitas": TINGKAT,
        "rujukan_status": RUJUKAN_STATUS,
        "tas_siaga": TAS_SIAGA,
        "kuis": KUIS,
        "latihan_rute": {
            "endpoint": "/api/public/edukasi/latihan-rute",
            "radius_km": RADIUS_LATIHAN_KM,
            "keterangan": "Coba rute keluar dari zona fiktif di sekitar gunung pilihan Anda.",
        },
    }


def zona_fiktif(lat: float, lng: float, radius_km: float):
    return geo.circle(lat, lng, radius_km)
