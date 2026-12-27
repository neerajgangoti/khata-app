"""Show money the Indian way: 1234567 rupees becomes ₹12,34,567."""


def group_indian(number: int) -> str:
    digits = str(number)
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while head:
        groups.append(head[-2:])
        head = head[:-2]
    return ",".join(groups[::-1] + [tail])


def inr(paise: int) -> str:
    rupees, rest = divmod(abs(paise), 100)
    sign = "-" if paise < 0 else ""
    return f"{sign}₹{group_indian(rupees)}.{rest:02d}"


def inr_short(paise: int) -> str:
    """Whole rupees, for headings and charts. 50 paise rounds up.

    round() is avoided here: Python rounds 10.5 to 10, the nearest even number.
    """
    sign = "-" if paise < 0 else ""
    return f"{sign}₹{group_indian((abs(paise) + 50) // 100)}"
