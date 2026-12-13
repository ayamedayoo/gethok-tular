"""Konfigurasi dari environment. Tidak ada nilai rahasia default di kode."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # MAGMA
    magma_base_url: str = "https://vsi.esdm.go.id/data"
    magma_mode: Literal["fixture", "live"] = "fixture"
    magma_app_id: str = ""
    magma_secret_key: str = ""
    magma_daily_soft_limit: int = 4500
    magma_per_minute: int = 50
    magma_timeout_s: float = 15.0
    fixtures_dir: Path = BACKEND_DIR / "fixtures" / "magma"
    simulation_dir: Path = BACKEND_DIR / "fixtures" / "simulation"

    # Backend
    app_env: Literal["development", "test", "staging", "production"] = "development"
    app_base_url: str = "http://localhost:8000"
    frontend_origin: str = "http://localhost:5173"
    database_url: str = "postgresql+psycopg://gethok:gethok@localhost:5432/gethok"
    valkey_url: str = "redis://localhost:6379/0"
    jwt_secret: str = ""
    fernet_key: str = ""
    ed25519_private_key_path: Path = Path("./secrets/ed25519.key")
    seed_demo_password: str = ""
    seed_juri_password: str = ""
    simulation_enabled: bool = False
    scheduler_enabled: bool = False

    # Layanan
    ntfy_base_url: str = "http://ntfy:80"
    ntfy_public_url: str = "https://ntfy.sh"
    ntfy_topic_prefix: str = "gt-kec-"
    ntfy_sim_topic_prefix: str = "gt-sim-"
    mqtt_host: str = "mosquitto"
    mqtt_port: int = 8883
    mqtt_username: str = ""
    mqtt_password: str = ""
    mqtt_enabled: bool = False
    mqtt_tls: bool = True
    mqtt_ca_path: Path | None = None

    # Modul evakuasi (F07/F09)
    valhalla_url: str = "http://valhalla:8002"
    valhalla_timeout_s: float = 10.0
    valhalla_language: str = "en-US"
    pickup_solver_seconds: int = 5
    # F22 Gladi Digital: ekstrak OSM yang sama dengan Valhalla (mis. infra/valhalla/merapi.osm.pbf)
    gladi_osm_path: Path | None = None
    # F24 laporan kerusakan: foto disimpan di luar repo; OpenCLIP opsional (extra "clip")
    damage_dir: Path = Path("./data/damage")
    damage_clip_enabled: bool = False
    damage_clip_model: str = "ViT-B-32"
    damage_clip_pretrained: str = "laion2b_s34b_b79k"
    # Pengumuman suara: eSpeak NG bawaan; piper hanya dengan suara berlisensi sesuai; none = mati
    tts_engine: Literal["espeak", "piper", "none"] = "espeak"
    tts_espeak_voice: str = "id"
    tts_speed_wpm: int = Field(default=145, ge=80, le=260)
    tts_piper_voice: Path | None = None
    tts_dir: Path = Path("./data/tts")
    # Data wilayah, pengungsian, dan akun awal; kosong = data demo Merapi (backend/seed)
    seed_dir: Path | None = None

    # Kanal SMS (SMS Gateway for Android, Apache-2.0) dan WhatsApp Cloud API (opsional, proprietary)
    sms_gateway_url: str = ""          # mis. http://192.168.1.20:8080 atau https://api.sms-gate.app/3rdparty/v1
    sms_gateway_user: str = ""
    sms_gateway_password: str = ""
    kanal_webhook_token: str = ""      # token rahasia di URL webhook SMS; kosong = webhook mati
    wa_phone_number_id: str = ""
    wa_access_token: str = ""
    wa_app_secret: str = ""            # verifikasi tanda tangan X-Hub-Signature-256
    wa_verify_token: str = ""
    wa_template: str = "gethok_kabar"  # templat pesan yang sudah disetujui Meta, 3 parameter
    wa_api_version: str = "v21.0"
    kanal_max_per_alert: int = Field(default=2000, ge=1, le=100000)
    kanal_sms_number_display: str = ""  # nomor gerbang SMS yang diumumkan ke warga
    kanal_wa_number_display: str = ""
    kanal_sim_numbers: str = ""        # nomor uji tim (koma); hanya ini yang menerima kabar simulasi

    # Modul sains (estimasi turunan, bukan informasi resmi PVMBG)
    open_meteo_url: str = "https://api.open-meteo.com/v1/forecast"
    lahar_osm_path: Path | None = None        # ekstrak OSM waterway=river|stream; kosong = pakai GLADI_OSM_PATH
    lahar_threshold_hourly_mm: float = 9.0    # Syarifuddin (2018); asumsi, perlu kalibrasi BPBD/BPPTKG
    lahar_threshold_2h_mm: float = 40.0
    lahar_threshold_accum_mm: float = 100.0
    sar_dir: Path = Path("./data/sar")
    paparan_osm_path: Path | None = None      # ekstrak OSM building=*; kosong = pakai GLADI_OSM_PATH
    paparan_ukuran_rumah_tangga: float = 3.5  # asumsi perencanaan, bukan angka resmi BPS
    dp_epsilon_rilis: float = 1.0             # privasi diferensial statistik pengungsian publik
    dp_anggaran_harian: float = 4.0

    # F23 Mata Kedua
    visual_dir: Path = Path("./data/frames")
    visual_cameras: str = ""  # id kamera dipisah koma, maks 3
    visual_retention_h: int = 72

    # Lainnya
    logistics_config: Path = BACKEND_DIR / "config" / "logistik.yaml"
    sender_domain: str = "gethok-tular.local"
    trust_proxy_headers: bool = Field(default=False)

    @property
    def is_dev(self) -> bool:
        return self.app_env in ("development", "test")


@lru_cache
def get_settings() -> Settings:
    return Settings()
