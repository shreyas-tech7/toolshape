"""Oracle plans for the Petstore tasks. Each takes `petstore`, an object with one method per spec operation.
Shape A runs them through its tools. Shape C runs the same source inside run_code.

The annotations are strings on purpose. `oracle.petstore_script` lifts this file's source into a script that
the sandbox runs, and the sandbox has no `typing` name. A quoted annotation is never evaluated, a bare one is.
"""

from typing import Any


def find_pet(petstore: "Any", name: "str") -> "dict[str, Any]":
    pets = []
    for status in ("available", "pending", "sold"):
        pets += petstore.findPetsByStatus(status=status)
    return next(p for p in pets if p["name"] == name)


def p01(petstore: "Any") -> None:
    petstore.updatePetWithForm(petId=14, status="sold")


def p02(petstore: "Any") -> None:
    petstore.updatePetWithForm(petId=19, name="Sunshine")


def p03(petstore: "Any") -> None:
    petstore.deleteOrder(orderId=13)


def p04(petstore: "Any") -> None:
    petstore.deletePet(petId=23)


def p05(petstore: "Any") -> None:
    petstore.updateUser(username="cnair", phone="55599")


def p06(petstore: "Any") -> None:
    petstore.updatePetWithForm(petId=find_pet(petstore, "Milo")["id"], status="sold")


def p07(petstore: "Any") -> None:
    pet = find_pet(petstore, "Rex")
    petstore.updatePet(**{**pet, "tags": pet["tags"] + [{"name": "vaccinated"}]})


def p08(petstore: "Any") -> None:
    petstore.deleteUser(username="dlarsen")


def p09(petstore: "Any") -> None:
    petstore.placeOrder(petId=find_pet(petstore, "Kiwi")["id"], quantity=2)


def p10(petstore: "Any") -> None:
    petstore.updateUser(username="bkoh", email="ben.koh@petstore.test")


def p11(petstore: "Any") -> None:
    petstore.addPet(name="Shadow", category={"id": 2, "name": "Cats"}, status="available", photoUrls=["https://img.petstore.test/shadow.jpg"])


def p12(petstore: "Any") -> None:
    petstore.updatePetWithForm(petId=find_pet(petstore, "Bella")["id"], status="sold")
    petstore.deleteOrder(orderId=13)


def p13(petstore: "Any") -> None:
    petstore.createUser(username="fpatel", firstName="Farah", lastName="Patel", email="farah@petstore.test")


def p14(petstore: "Any") -> None:
    petstore.updatePetWithForm(petId=find_pet(petstore, "Dory")["id"], name="Marlin", status="pending")


def p15(petstore: "Any") -> None:
    order = petstore.getOrderById(orderId=15)
    petstore.deleteOrder(orderId=15)
    petstore.updatePetWithForm(petId=order["petId"], status="available")


def p16(petstore: "Any") -> None:
    for pet in petstore.findPetsByStatus(status="pending"):
        petstore.updatePetWithForm(petId=pet["id"], status="available")


def p17(petstore: "Any") -> None:
    for pet in petstore.findPetsByStatus(status="available"):
        if pet["category"]["name"] == "Fish":
            petstore.updatePetWithForm(petId=pet["id"], status="sold")


def p18(petstore: "Any") -> None:
    for order_id in range(10, 18):
        try:
            order = petstore.getOrderById(orderId=order_id)
        except Exception:  # noqa: BLE001 - a missing order is a 404
            continue
        if order["status"] == "delivered":
            petstore.deleteOrder(orderId=order_id)


def p19(petstore: "Any") -> None:
    petstore.createUsersWithListInput(body=[
        {"username": "gwu", "firstName": "Grace", "lastName": "Wu", "email": "grace@petstore.test"},
        {"username": "hkim", "firstName": "Hana", "lastName": "Kim", "email": "hana@petstore.test"}])


def p20(petstore: "Any") -> None:
    for pet in petstore.findPetsByTags(tags=["indoor"]):
        petstore.updatePetWithForm(petId=pet["id"], status="sold")


def p21(petstore: "Any") -> None:
    count = petstore.getInventory().get("available", 0)
    petstore.placeOrder(petId=10, quantity=count)


def p22(petstore: "Any") -> None:
    petstore.updatePetWithForm(petId=petstore.getOrderById(orderId=14)["petId"], status="sold")


def p23(petstore: "Any") -> None:
    for pet in petstore.findPetsByStatus(status="sold"):
        if pet["category"]["name"] in ("Cats", "Birds"):
            petstore.updatePet(**{**pet, "tags": pet["tags"] + [{"name": "adopted"}]})


def p24(petstore: "Any") -> None:
    for pet in petstore.findPetsByTags(tags=["talking"]):
        if pet["status"] == "available":
            petstore.placeOrder(petId=pet["id"], quantity=1)


def p25(petstore: "Any") -> None:
    best: Any = None
    for order_id in range(10, 18):
        try:
            order = petstore.getOrderById(orderId=order_id)
            petstore.getPetById(petId=order["petId"])
        except Exception:  # noqa: BLE001 - a missing order or pet is a 404
            continue
        if best is None or order["quantity"] > best["quantity"]:
            best = order
    petstore.deleteOrder(orderId=best["id"])
