def price(fee, mode, plan):
    """Return (total, due_now) in naira. Online classes get 10% off, paying in full 5% off.
    'half' means half the total is paid now. Integer maths, rounded half up."""
    total = (fee * (90 if mode == 'Online' else 100) * (95 if plan == 'full' else 100) + 5000) // 10000
    return total, total if plan == 'full' else (total + 1) // 2
