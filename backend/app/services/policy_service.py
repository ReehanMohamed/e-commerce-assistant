"""Deterministic store delivery and return policy information."""

from typing import Any


STORE_POLICIES: dict[str, Any] = {
    "delivery": {
        "standard_shipping": "3-5 business days across major cities; 5-7 business days for remote areas.",
        "express_shipping": "1-2 business days where available.",
        "shipping_cost": "Free standard shipping on orders over Rs. 10,000; Rs. 250 flat fee otherwise.",
        "order_tracking": "A tracking number and estimated delivery date are assigned once an order is confirmed.",
    },
    "returns": {
        "return_window": "14 days from the date of delivery for unused items in original packaging with all accessories.",
        "damaged_or_defective": "Free replacement or full refund within 7 days if an item arrives damaged or defective.",
        "refund_timeline": "Refunds are processed within 5-7 business days after quality inspection.",
        "non_returnable": "Opened earphones/in-ear audio gear (for hygiene) and physically damaged items due to misuse.",
    },
}


class PolicyService:
    """Provides verified store delivery and return policy details."""

    def get_delivery_policy(self) -> dict[str, Any]:
        return STORE_POLICIES["delivery"]

    def get_return_policy(self) -> dict[str, Any]:
        return STORE_POLICIES["returns"]

    def get_all_policies(self) -> dict[str, Any]:
        return STORE_POLICIES
