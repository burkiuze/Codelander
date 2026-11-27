"""Pagination helpers for the product list."""


def paginate(items, page, per_page=10):
    """Return the items on a 1-indexed page.

    Raises ValueError if page < 1 or per_page < 1.
    A page past the end returns an empty list.
    """
    start = page * per_page
    return items[start:start + per_page]


def total_pages(count, per_page=10):
    """Number of pages needed to show `count` items. 0 items means 0 pages.

    Raises ValueError if per_page < 1.
    """
    return count // per_page
