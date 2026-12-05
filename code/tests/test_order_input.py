import pytest
from app.order_input import OrderInput
from pydantic import ValidationError


@pytest.mark.parametrize("quantity", [0, -1, 1001, 1.5, True, "2"])
def test_quantity_must_be_a_bounded_positive_integer(quantity):
    with pytest.raises(ValidationError) as error:
        OrderInput(items=[{"product_id": 1, "quantity": quantity}])
    assert error.value.errors()[0]["loc"] == ("items", 0, "quantity")


@pytest.mark.parametrize("field", ["owner_id", "ownerId", "totalPrice"])
def test_order_accepts_only_the_list_of_items(field):
    with pytest.raises(ValidationError) as error:
        OrderInput.model_validate({"items": [{"product_id": 1, "quantity": 2}], field: 1})
    assert error.value.errors()[0]["type"] == "extra_forbidden"


def test_unit_price_cannot_be_set_in_the_item():
    with pytest.raises(ValidationError) as error:
        OrderInput(items=[{"product_id": 1, "quantity": 2, "price": 130}])
    assert error.value.errors()[0]["loc"] == ("items", 0, "price")


def test_valid_order_accepts_exact_boundary():
    order = OrderInput(items=[{"product_id": 1, "quantity": 1000}])
    assert order.items[0].quantity == 1000


def test_repeated_product_is_rejected():
    with pytest.raises(ValidationError, match="only once"):
        OrderInput(items=[{"product_id": 1, "quantity": 1}] * 2)
