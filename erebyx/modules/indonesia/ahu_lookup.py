"""Lookup nama perseroan pada layanan publik AHU."""

from html.parser import HTMLParser
from urllib.parse import urlencode

import requests
from erebyx.core.module_base import ModuleResult, OSINTModule
from erebyx.utils.http_client import HttpClient

AHU_SEARCH_URL = "https://ahu.go.id/pencarian/profil-pt"


class _TextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        value = " ".join(data.split())
        if value:
            self.parts.append(value)


class AhuLookupModule(OSINTModule):
    name = "ahu_lookup"
    description = "Lookup publik nama perseroan melalui AHU Kemenkumham"
    category = "indonesia"
    requires_api_key = False

    def validate_target(self, target: str) -> bool:
        # Target di sini berupa nama badan hukum, bukan nomor
        candidate = target.strip()
        return len(candidate) >= 3 and "\n" not in candidate and "\r" not in candidate

    def run(self, target: str) -> ModuleResult:
        name = target.strip()
        if not self.validate_target(name):
            return self._fail(target, "Nama badan hukum minimal 3 karakter dan tidak boleh mengandung newline")
        url = f"{AHU_SEARCH_URL}?{urlencode({'tipe': 'perseroan', 'nama': name})}"
        try:
            response = HttpClient(rate_limit_seconds=1.0).get(url)
            response.raise_for_status()
        except requests.RequestException as exc:
            return self._fail(target, f"AHU request failed: {exc}")

        parser = _TextParser()
        parser.feed(response.text)
        text = " ".join(parser.parts)
        captcha = "recaptcha" in response.text.lower() or "captcha" in response.text.lower()
        result_status = "captcha_or_manual_verification" if captcha and name.lower() not in text.lower() else (
            "found" if name.lower() in text.lower() else "no_match_or_results_not_public"
        )
        return self._success(
            target=name,
            data={
                "nama_dicari": name,
                "status": result_status,
                "jenis_badan_hukum": "Perseroan Terbatas",
                "hasil_teks": text[:4000],
                "catatan": "AHU dapat meminta reCAPTCHA; modul tidak melakukan bypass CAPTCHA.",
            },
            source_urls=[url],
        )
