from apps.market.views import public_get
from config.api_utils import market_response, paginate, search
from services import market_data

from .models import Announcement
from .serializers import AnnouncementSerializer


def listing(request, result, *fields):
    page, meta = paginate(search(result["data"], request, *fields), request)
    return market_response(result, page, **meta)


@public_get
def ipo(request):
    return market_response(market_data.ipos())


@public_get
def dividends(request):
    return listing(request, market_data.dividends(), "symbol", "fiscalYear")


@public_get
def notices(request):
    own = AnnouncementSerializer(Announcement.objects.filter(is_active=True)[:20], many=True).data
    result = market_data.notices()
    page, meta = paginate(search(result["data"], request, "title"), request)
    return market_response(result, page, announcements=own, **meta)


@public_get
def disclosures(request):
    return listing(request, market_data.disclosures(), "symbol", "title")
