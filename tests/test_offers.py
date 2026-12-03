import json
from datetime import date
from pathlib import Path

from backend.main import load_active_offers


def _write_offers(tmp_path: Path, offers: list) -> Path:
    path = tmp_path / "offers.json"
    path.write_text(json.dumps({"offers": offers}), encoding="utf-8")
    return path


def test_active_upcoming_expired_disabled_and_invalid_offers(tmp_path, monkeypatch):
    offers_file = _write_offers(
        tmp_path,
        [
            {
                "id": "active",
                "title": "FLAT 15% OFF",
                "description": "Active offer",
                "discount_percent": 15,
                "coupon_code": "BREW15",
                "start_date": "2026-11-01",
                "end_date": "2026-12-31",
                "enabled": True,
            },
            {
                "id": "upcoming",
                "title": "UPCOMING",
                "start_date": "2027-01-01",
                "end_date": "2027-01-31",
                "enabled": True,
            },
            {
                "id": "expired",
                "title": "EXPIRED",
                "start_date": "2026-01-01",
                "end_date": "2026-02-01",
                "enabled": True,
            },
            {
                "id": "disabled",
                "title": "DISABLED",
                "start_date": "2026-11-01",
                "end_date": "2026-12-31",
                "enabled": False,
            },
            {
                "id": "invalid-date",
                "title": "BAD DATE",
                "start_date": "not-a-date",
                "end_date": "2026-12-31",
                "enabled": True,
            },
        ],
    )
    monkeypatch.setattr("backend.main.OFFERS_PATH", offers_file)

    active = load_active_offers(today=date(2026, 12, 3))
    assert [o["id"] for o in active] == ["active"]

    upcoming = load_active_offers(today=date(2027, 1, 15))
    assert [o["id"] for o in upcoming] == ["upcoming"]

    none_active = load_active_offers(today=date(2026, 6, 1))
    assert none_active == []
