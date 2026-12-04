"""Public NIB/NPWP format and OSS lookup landing-page module."""

import re
import requests
from erebyx.core.module_base import ModuleResult, OSINTModule
from erebyx.utils.http_client import HttpClient

OSS_URL = "https://oss.go.id/id"


class NpwpOssLookupModule(OSINTModule):
    name = "npwp_oss_lookup"
    description = "Validasi NIB/NPWP dan pemeriksaan halaman lookup publik OSS"
    category = "indonesia"
    requires_api_key = False

    def validate_target(self, target: str) -> bool:
        digits_only = re.sub(r"[.\- ]", "", target.strip())
        return digits_only.isdigit() and len(digits_only) in (13, 15, 16)

    def run(self, target: str) -> ModuleResult:
        value = re.sub(r"[.\- ]", "", target.strip())
        if not self.validate_target(value):
            return self._fail(target, "Target harus berupa NIB 13 digit atau NPWP 15/16 digit")
        try:
            response = HttpClient(rate_limit_seconds=1.0).get(OSS_URL)
            response.raise_for_status()
        except requests.RequestException as exc:
            return self._fail(target, f"OSS request failed: {exc}")
        is_nib = len(value) == 13
        return self._success(
            target=value,
            data={
                "nomor_dicari": value,
                "jenis_identitas": "NIB" if is_nib else "NPWP",
                "status": "lookup_page_available" if is_nib else "npwp_direct_lookup_not_published",
                "nama_perusahaan": None,
                "catatan": (
                    "OSS menyediakan pencarian NIB publik pada halaman ini; detail hasil diproses oleh aplikasi web."
                    if is_nib else
                    "OSS publik menerima NIB; NPWP tidak dipakai sebagai query langsung pada halaman publik."
                ),
            },
            source_urls=[OSS_URL],
        )
