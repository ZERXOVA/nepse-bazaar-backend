from rest_framework.response import Response


def paginate(items, request):
    try:
        page = max(int(request.GET.get("page", 1)), 1)
        limit = min(max(int(request.GET.get("limit", 50)), 1), 500)
    except ValueError:
        page, limit = 1, 50
    return items[(page - 1) * limit: page * limit], {"count": len(items), "page": page, "limit": limit}


def market_response(result, data=None, **extra):
    """Every market reply shows when the data was fetched and whether it is stale."""
    return Response({"last_updated": result["last_updated"], "stale": result["stale"], **extra,
                     "data": result["data"] if data is None else data})


def search(items, request, *fields):
    term = request.GET.get("search", "").lower()
    if not term:
        return items
    return [i for i in items if any(term in str(i.get(f, "")).lower() for f in fields)]
