"""Suppress alerts until a violation persists across cycles."""


def should_alert(
    violation: dict,
    previous_violations: dict,
) -> bool:
    """Return True only if this violation was also present in the previous cycle."""
    key = (violation["product"], violation["retailer"])
    return key in previous_violations


if __name__ == "__main__":
    previous = {
        ("Widget Pro X1", "RetailerA"): {"severity": "high"},
    }

    new_this_cycle = [
        {"product": "Widget Pro X1", "retailer": "RetailerA", "severity": "high"},
        {"product": "Widget Pro X1", "retailer": "RetailerB", "severity": "low"},
    ]

    for v in new_this_cycle:
        if should_alert(v, previous):
            print(f"ALERT: {v['product']} @ {v['retailer']} -- persisted from last cycle")
        else:
            print(f"SKIP:  {v['product']} @ {v['retailer']} -- first observation, watching")
