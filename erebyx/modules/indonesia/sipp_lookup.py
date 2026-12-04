"""Conservative public SIPP court-page checker."""

import os
import requests
from erebyx.core.module_base import ModuleResult, OSINTModule
from erebyx.utils.http_client import HttpClient

EXCLUDED_CATEGORIES = ("anak", "kesusilaan", "asusila", "perceraian anak")
DEFAULT_COURTS = ("https://sipp.pn-jakartapusat.go.id/", "https://sipp.pn-surabayakota.go.id/")


def _court_urls() -> list[str]:
    raw = os.getenv("EREBYX_SIPP_COURTS")
    return [x.strip() for x in raw.split(",") if x.strip()] if raw else list(DEFAULT_COURTS)


class SippLookupModule(OSINTModule):
    name = "sipp_lookup"
    description = "Pemeriksaan halaman publik SIPP pengadilan dengan filter privasi"
    category = "indonesia"
    requires_api_key = False

    def validate_target(self, target: str) -> bool:
        # Target berupa nama pihak yang dicari
        candidate = target.strip()
        return len(candidate) >= 3 and "\n" not in candidate and "\r" not in candidate

    def run(self, target: str) -> ModuleResult:
        name = target.strip()
        if not self.validate_target(name):
            return self._fail(target, "Nama pihak minimal 3 karakter dan tidak boleh mengandung newline")
        checked: list[dict[str, object]] = []
        client = HttpClient(rate_limit_seconds=1.0)
        for url in _court_urls():
            try:
                response = client.get(url)
                response.raise_for_status()
                body = response.text
                lower = body.lower()
                visible_match = name.lower() in lower
                excluded = any(category in lower for category in EXCLUDED_CATEGORIES)
                checked.append({"url": url, "status": "reachable", "name_seen": visible_match, "excluded_content_detected": excluded})
            except requests.RequestException as exc:
                checked.append({"url": url, "status": "unreachable", "error": str(exc)})
        return self._success(
            target=name,
            data={
                "nama_dicari": name,
                "perkara_ditemukan": [],
                "pengadilan_dicek": checked,
                "catatan": "Pemeriksaan hanya halaman publik; tidak mengirim query otomatis dan tidak melewati pembatasan akses.",
            },
            source_urls=_court_urls(),
        )
