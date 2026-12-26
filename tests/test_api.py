from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from unittest import TestCase
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from backend.main import create_app
from backend.store import MemoryStore

class BookingTests(TestCase):
    def setUp(self):
        self.client = TestClient(create_app(MemoryStore()))
        today = datetime.now(ZoneInfo("Europe/London")).date()
        weekday = today + timedelta(days=1)
        while weekday.weekday() >= 5:
            weekday += timedelta(days=1)
        self.sunday = weekday + timedelta(days=6-weekday.weekday())
        self.body = {"service":"mot","appointment_date":weekday.isoformat(), "appointment_time":"10:30",
                     "registration":"AB71 XYZ","customer_name":"Demo Customer","confirmed":True}
        self.headers = {"X-Session":"test-session"}

    def booking(self, patch=None, session=None):
        return self.client.post("/bookings", json={**self.body, **(patch or {})},
                                headers=session or self.headers).json()

    def test_availability(self):
        r = self.client.get("/availability",params={"service":"mot","appointment_date":self.body["appointment_date"]})
        self.assertEqual(r.json()["available_slots"], ["10:30","14:00"])

    def test_sunday_closed(self):
        r = self.client.get("/availability",params={"service":"mot","appointment_date":self.sunday.isoformat()})
        self.assertEqual(r.json()["status"],"unavailable")

    def test_confirmation(self):
        self.assertEqual(self.booking({"confirmed":False})["status"],"confirmation_required")

    def test_invalid_registration(self):
        self.assertEqual(self.booking({"registration":"no"})["status"],"invalid_registration")

    def test_invalid_slot(self):
        self.assertEqual(self.booking({"appointment_time":"03:30"})["status"],"invalid_slot")

    def test_idempotent_retry(self):
        first=self.booking()
        second=self.booking()
        self.assertEqual(first["booking_reference"],second["booking_reference"])
        self.assertTrue(second["replayed"])

    def test_competing_booking(self):
        self.assertEqual(self.booking()["status"],"success")
        self.assertEqual(self.booking(session={"X-Session":"other"})["status"],"slot_unavailable")

    def test_reserved_slot_hidden(self):
        self.booking()
        result=self.client.get("/availability",params={"service":"mot","appointment_date":self.body["appointment_date"]}).json()
        self.assertEqual(result["available_slots"],["14:00"])

    def test_concurrent_booking(self):
        with ThreadPoolExecutor(2) as pool:
            results=list(pool.map(lambda n:self.booking(session={"X-Session":f"s{n}"}),[1,2]))
        self.assertCountEqual([r["status"] for r in results],["success","slot_unavailable"])

    def test_repair_privacy_fixture(self):
        url="/repairs/status"
        self.assertEqual(self.client.post(url,json={"reference":"REP-1001","registration":"AB71 XYZ"}).json()["status"],"success")
        self.assertEqual(self.client.post(url,json={"reference":"REP-1001","registration":"ZZ99 ZZZ"}).json(),{"status":"not_found"})

    def test_missing_session_header(self):
        self.assertEqual(self.client.post("/bookings",json=self.body).status_code,422)
