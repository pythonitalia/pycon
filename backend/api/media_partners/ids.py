import strawberry


def as_pk(id: strawberry.ID | int | None) -> int | None:
    # A lookup with a non-numeric id raises instead of finding nothing.
    value = str(id)
    if not (value.isascii() and value.isdigit()):
        return None

    return int(value)
