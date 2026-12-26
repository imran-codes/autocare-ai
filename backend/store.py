"""Atomic reservation: one booking per slot, with safe same-session retries."""
from threading import Lock
from uuid import uuid4

def reserve_record(existing, request):
    if existing:
        if all(existing.get(key) == value for key, value in request.items()):
            return {"status": "success", "booking_reference": existing["booking_reference"],
                    "replayed": True}, None
        return {"status": "slot_unavailable"}, None
    record = {**request, "booking_reference": "AC-" + uuid4().hex[:10].upper()}
    return {"status": "success", "booking_reference": record["booking_reference"],
            "replayed": False}, record

class MemoryStore:
    """Local tests only; data is lost when process exits."""
    def __init__(self):
        self.records = {}
        self.lock = Lock()

    def occupied(self, key):
        with self.lock:
            return key in self.records

    def reserve(self, key, request):
        with self.lock:
            result, record = reserve_record(self.records.get(key), request)
            if record:
                self.records[key] = record
            return result

class FirestoreStore:
    def __init__(self, collection="demo_bookings"):
        from google.cloud import firestore
        self.firestore = firestore
        self.db = firestore.Client()
        self.collection = self.db.collection(collection)

    def occupied(self, key):
        return self.collection.document(key).get().exists

    def reserve(self, key, request):
        ref = self.collection.document(key)
        @self.firestore.transactional
        def transact(transaction):
            snap = ref.get(transaction=transaction)
            result, record = reserve_record(snap.to_dict() if snap.exists else None, request)
            if record:
                transaction.create(ref, record)
            return result
        return transact(self.db.transaction())
