"""In-memory store for the Petstore mock. The seed starts from the example values in the spec
(pet 10 "doggie" in category Dogs, order 10, user "theUser") and adds rows in the same form."""

from __future__ import annotations

import copy
import itertools
from typing import Any

CATEGORIES = {1: "Dogs", 2: "Cats", 3: "Birds", 4: "Fish"}
STATUSES = ("available", "pending", "sold")
ORDER_STATUSES = ("placed", "approved", "delivered")

# (id, name, category id, status, tags). Pet 10 is the spec's example.
_PETS = [
    (10, "doggie", 1, "available", ["friendly"]), (11, "Rex", 1, "available", ["large", "trained"]), (12, "Bella", 1, "pending", ["small"]),
    (13, "Max", 1, "sold", ["large"]), (14, "Luna", 2, "available", ["indoor"]), (15, "Milo", 2, "available", ["indoor", "kitten"]),
    (16, "Cleo", 2, "sold", ["outdoor"]), (17, "Simba", 2, "pending", ["kitten"]), (18, "Kiwi", 3, "available", ["talking"]),
    (19, "Sunny", 3, "available", []), (20, "Blue", 3, "sold", ["talking"]), (21, "Nemo", 4, "available", ["freshwater"]),
    (22, "Dory", 4, "available", ["saltwater"]), (23, "Bubbles", 4, "pending", ["freshwater"]), (24, "Charlie", 1, "available", ["small", "trained"]),
    (25, "Daisy", 1, "available", ["friendly", "small"]), (26, "Oscar", 2, "available", ["indoor"]), (27, "Pepper", 3, "pending", []),
    (28, "Goldie", 4, "sold", ["freshwater"]), (29, "Rocky", 1, "pending", ["large"]),
]
_TAG_IDS = {name: i for i, name in enumerate(sorted({t for p in _PETS for t in p[4]}), start=1)}
# (id, pet id, quantity, ship date, status, complete). Order 10 is the spec's example.
_ORDERS = [
    (10, 198772, 7, "2026-03-01T10:00:00Z", "approved", True), (11, 13, 1, "2026-02-10T09:00:00Z", "delivered", True),
    (12, 16, 1, "2026-02-14T12:00:00Z", "delivered", True), (13, 12, 1, "2026-03-20T15:00:00Z", "placed", False),
    (14, 17, 2, "2026-03-22T11:00:00Z", "approved", False), (15, 23, 3, "2026-03-25T08:30:00Z", "placed", False),
    (16, 20, 1, "2026-01-30T16:00:00Z", "delivered", True), (17, 27, 1, "2026-03-28T10:15:00Z", "placed", False),
]
# (id, username, first, last, email, phone, status). User 10 is the spec's example.
_USERS = [
    (10, "theUser", "John", "James", "john@email.com", "12345", 1), (11, "amaya", "Amaya", "Ortiz", "amaya@petstore.test", "55501", 1),
    (12, "bkoh", "Ben", "Koh", "ben@petstore.test", "55502", 1), (13, "cnair", "Chitra", "Nair", "chitra@petstore.test", "55503", 0),
    (14, "dlarsen", "Dag", "Larsen", "dag@petstore.test", "55504", 1), (15, "emeyer", "Eva", "Meyer", "eva@petstore.test", "55505", 2),
]


Row = dict[str, Any]
Table = dict[int, Row]
Data = dict[str, Table]


def seed() -> Data:
    pets: Table = {i: {"id": i, "name": n, "category": {"id": c, "name": CATEGORIES[c]}, "photoUrls": [f"https://img.petstore.test/{i}.jpg"],
                       "tags": [{"id": _TAG_IDS[t], "name": t} for t in tags], "status": s} for i, n, c, s, tags in _PETS}
    orders: Table = {i: {"id": i, "petId": p, "quantity": q, "shipDate": d, "status": s, "complete": c} for i, p, q, d, s, c in _ORDERS}
    users: Table = {i: {"id": i, "username": u, "firstName": f, "lastName": la, "email": e, "password": "12345", "phone": ph,
                        "userStatus": st} for i, u, f, la, e, ph, st in _USERS}
    return {"pets": pets, "orders": orders, "users": users}


class ApiError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def _int(name: str, v: Any) -> int:
    if isinstance(v, int) and not isinstance(v, bool):
        return v
    try:
        return int(str(v))
    except ValueError:
        raise ApiError(400, f"{name} must be an integer") from None


class PetDB:
    data: Data
    calls: list[str]
    next_id: itertools.count[int]

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.data = seed()
        self.calls = []
        self.next_id = itertools.count(100)

    def dump(self) -> Data:
        return copy.deepcopy(self.data)

    def call(self, name: str, args: dict[str, Any]) -> Any:
        self.calls.append(name)
        return getattr(self, name)(**args)

    # pets
    def _pet(self, petId: Any) -> Row:
        pet = self.data["pets"].get(_int("petId", petId))
        if pet is None:
            raise ApiError(404, f"pet {petId} not found")
        return pet

    def _check_pet(self, body: dict[str, Any]) -> Row:
        if not isinstance(body.get("name"), str) or not body["name"].strip():
            raise ApiError(400, "name is required and must be a string")
        if not isinstance(body.get("photoUrls"), list):
            raise ApiError(400, "photoUrls is required and must be a list of strings")
        if body.get("status") is not None and body["status"] not in STATUSES:
            raise ApiError(400, f"status must be one of {', '.join(STATUSES)}")
        cat = body.get("category")
        if cat is not None and not (isinstance(cat, dict) and set(cat) <= {"id", "name"}):
            raise ApiError(400, "category must be an object with id and name")
        if cat is not None and "name" not in cat and cat.get("id") is not None:
            cid = _int("category id", cat["id"])
            if cid in CATEGORIES:
                cat = {"id": cid, "name": CATEGORIES[cid]}
        tags = body.get("tags") or []
        if not (isinstance(tags, list) and all(isinstance(t, dict) and set(t) <= {"id", "name"} for t in tags)):
            raise ApiError(400, "tags must be a list of objects with id and name")
        return {"name": body["name"], "category": cat, "photoUrls": [str(u) for u in body["photoUrls"]], "tags": tags,
                "status": body.get("status")}

    def addPet(self, **body: Any) -> Row:
        fields = self._check_pet(body)
        pid = _int("id", body["id"]) if body.get("id") is not None else next(self.next_id)
        if pid in self.data["pets"]:
            raise ApiError(400, f"pet {pid} already exists")
        self.data["pets"][pid] = {"id": pid, **fields}
        return self.data["pets"][pid]

    def updatePet(self, **body: Any) -> Row:
        if body.get("id") is None:
            raise ApiError(400, "id is required to update a pet")
        pet = self._pet(body["id"])
        pet.update(self._check_pet(body))
        return pet

    def findPetsByStatus(self, status: Any) -> list[Row]:
        wanted = [s.strip() for s in str(status).split(",") if s.strip()]
        bad = [s for s in wanted if s not in STATUSES]
        if bad or not wanted:
            raise ApiError(400, f"status must be one or more of {', '.join(STATUSES)}")
        return [p for _, p in sorted(self.data["pets"].items()) if p["status"] in wanted]

    def findPetsByTags(self, tags: Any = None) -> list[Row]:
        wanted = {t.strip() for item in (tags or []) for t in str(item).split(",") if t.strip()}
        return [p for _, p in sorted(self.data["pets"].items()) if wanted & {t["name"] for t in p["tags"]}]

    def getPetById(self, petId: Any) -> Row:
        return self._pet(petId)

    def updatePetWithForm(self, petId: Any, name: Any = None, status: Any = None) -> Row:
        pet = self._pet(petId)
        if status is not None and status not in STATUSES:
            raise ApiError(400, f"status must be one of {', '.join(STATUSES)}")
        if name is not None:
            pet["name"] = name
        if status is not None:
            pet["status"] = status
        return pet

    def deletePet(self, petId: Any) -> Row:
        self._pet(petId)
        del self.data["pets"][_int("petId", petId)]
        return {"message": f"pet {petId} deleted"}

    def uploadFile(self, petId: Any, additionalMetadata: Any = None) -> Row:
        self._pet(petId)
        return {"code": 200, "type": "unknown", "message": f"no file sent for pet {petId}"}

    # store
    def getInventory(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for p in self.data["pets"].values():
            if p["status"]:
                out[p["status"]] = out.get(p["status"], 0) + 1
        return out

    def placeOrder(self, **body: Any) -> Row:
        pet_id = _int("petId", body.get("petId")) if body.get("petId") is not None else None
        if pet_id is None:
            raise ApiError(400, "petId is required")
        self._pet(pet_id)
        qty = _int("quantity", body.get("quantity", 1))
        if qty < 1:
            raise ApiError(400, "quantity must be 1 or more")
        status = body.get("status") or "placed"
        if status not in ORDER_STATUSES:
            raise ApiError(400, f"status must be one of {', '.join(ORDER_STATUSES)}")
        oid = _int("id", body["id"]) if body.get("id") is not None else next(self.next_id)
        if oid in self.data["orders"]:
            raise ApiError(400, f"order {oid} already exists")
        self.data["orders"][oid] = {"id": oid, "petId": pet_id, "quantity": qty, "shipDate": body.get("shipDate"),
                                    "status": status, "complete": bool(body.get("complete", False))}
        return self.data["orders"][oid]

    def _order(self, orderId: Any) -> Row:
        o = self.data["orders"].get(_int("orderId", orderId))
        if o is None:
            raise ApiError(404, f"order {orderId} not found")
        return o

    def getOrderById(self, orderId: Any) -> Row:
        return self._order(orderId)

    def deleteOrder(self, orderId: Any) -> Row:
        self._order(orderId)
        del self.data["orders"][_int("orderId", orderId)]
        return {"message": f"order {orderId} deleted"}

    # users
    def _user(self, username: Any) -> Row:
        hit = next((u for u in self.data["users"].values() if u["username"] == username), None)
        if hit is None:
            raise ApiError(404, f"user {username} not found")
        return hit

    def _check_user(self, body: dict[str, Any]) -> Row:
        if not isinstance(body.get("username"), str) or not body["username"].strip():
            raise ApiError(400, "username is required")
        keys = ("firstName", "lastName", "email", "password", "phone")
        out = {k: body.get(k) for k in keys}
        out["userStatus"] = _int("userStatus", body.get("userStatus", 0) or 0)
        return out

    def createUser(self, **body: Any) -> Row:
        fields = self._check_user(body)
        if any(u["username"] == body["username"] for u in self.data["users"].values()):
            raise ApiError(400, f"username {body['username']} is taken")
        uid = _int("id", body["id"]) if body.get("id") is not None else next(self.next_id)
        if uid in self.data["users"]:
            raise ApiError(400, f"user id {uid} already exists")
        self.data["users"][uid] = {"id": uid, "username": body["username"], **fields}
        return self.data["users"][uid]

    def createUsersWithListInput(self, body: Any) -> Any:
        if not isinstance(body, list) or not body:
            raise ApiError(400, "body must be a non-empty list of users")
        made = [self.createUser(**u) for u in body]
        return made[-1]

    def loginUser(self, username: Any = None, password: Any = None) -> str:
        u = self._user(username)
        if u["password"] != password:
            raise ApiError(400, "invalid username or password")
        return f"logged in user session:{u['id']}"

    def logoutUser(self) -> str:
        return "User logged out"

    def getUserByName(self, username: Any) -> Row:
        return self._user(username)

    def updateUser(self, username: Any, **body: Any) -> Row:
        u = self._user(username)
        body.setdefault("username", username)
        fields = self._check_user(body)
        if body["username"] != username and any(x["username"] == body["username"] for x in self.data["users"].values()):
            raise ApiError(400, f"username {body['username']} is taken")
        u.update({"username": body["username"], **{k: v for k, v in fields.items() if body.get(k) is not None or k == "userStatus" and "userStatus" in body}})
        return u

    def deleteUser(self, username: Any) -> Row:
        u = self._user(username)
        del self.data["users"][u["id"]]
        return {"message": f"user {username} deleted"}
