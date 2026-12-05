"""Kira – ShopKart's shopping assistant.

A rule-based chatbot that understands free-text questions and answers them from
live data: product search (keywords, category, price range and sort order),
order tracking, cancellations and returns, wallet, cart, wishlist, coupons,
seller store stats and common help topics (payments, delivery, account).

It runs fully offline (no external AI service or API key) and only reads data
the current user is allowed to see. It never changes data – actions such as
"add to cart" or "cancel order" are offered as buttons/links that go through
the regular, validated API endpoints.

When GEMINI_API_KEY is configured, messages the rules can't answer well (free-form
questions, Hindi/Hinglish, follow-ups) are handed to Google Gemini, which uses the
same read-only handlers as tools – see ``gemini.py``. If Gemini is unavailable the
rule-based answer is used.
"""

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .config import settings
from .models import (
    RETURN_WINDOW_DAYS,
    CartItem,
    Category,
    Coupon,
    ItemStatus,
    Order,
    OrderItem,
    OrderStatus,
    PaymentMethod,
    Product,
    ReturnRequest,
    ReturnStatus,
    User,
    UserRole,
    WalletTransaction,
    WishlistItem,
)
from .routers.seller import LOW_STOCK_THRESHOLD, seller_stats
from .schemas import ChatAction, ChatOrder, ChatResponse, ProductOut
from .services import coupon_is_live, escape_like, format_inr, quote_coupon

BOT_NAME = "Kira"
MAX_PRODUCTS = 4
MAX_CANDIDATES = 300

# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------


def _normalize(message: str) -> str:
    text = message.lower().replace("\u20b9", " rs ")
    text = re.sub(r"[\u2019`]", "'", text)
    text = re.sub(r"(?<=\d),(?=\d)", "", text)  # 1,499 -> 1499
    text = re.sub(r"[^a-z0-9#&'.\-\s]", " ", text)
    text = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", text)  # keep decimal points only
    text = re.sub(r"(?<![a-z0-9])-|-(?![a-z0-9])", " ", text)  # keep hyphens inside words / ranges
    return re.sub(r"\s+", " ", text).strip()


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:['\-][a-z0-9]+)*", text)


def _rx(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern)


def _stem(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ches", "shes", "sses", "xes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _inr(amount: Decimal | float | int) -> str:
    text = format_inr(Decimal(str(amount)))
    return text[:-3] if text.endswith(".00") else text


def _plain(value: Decimal) -> str:
    """20000.00 -> '20000', 99.5 -> '99.5' (Decimal.normalize() would give '2E+4')."""
    return str(int(value)) if value == value.to_integral_value() else format(value.normalize(), "f")


def _day(value: datetime) -> str:
    return value.strftime("%d %b %Y").lstrip("0")


def _first_name(user: User | None) -> str:
    return user.full_name.split()[0] if user and user.full_name.strip() else ""


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Intent patterns (matched against normalised, lower-case text)
# ---------------------------------------------------------------------------

GREETING_WORDS = {
    "hi", "hii", "hiii", "hello", "helo", "hlo", "hey", "heya", "hola", "namaste", "namaskar", "yo", "sup",
    "good", "morning", "afternoon", "evening", "there", "bot", "kira", "shopkart", "assistant", "dear", "buddy",
}
THANKS_WORDS = {
    "thanks", "thank", "thankyou", "you", "thx", "ty", "tysm", "dhanyavad", "shukriya", "great", "awesome", "cool",
    "ok", "okay", "nice", "perfect", "so", "much", "a", "lot", "very", "kira", "got", "it", "alright", "fine", "good",
}
THANKS = _rx(r"\bthank")
BYE = _rx(r"\b(bye|goodbye|good bye|see you|see ya|cya|tata|good night)\b")
HELP = _rx(r"\b(help|menu|what can you do|who are you|what are you|features|how does this work|commands|options)\b")
CANCEL = _rx(r"\bcancel(l?ed|l?ing|lation)?\b")
RETURNS = _rx(r"\b(return(s|ed|ing)?|refunds?|refunded|replace(ment)?|exchange)\b")
ORDER_STRONG = _rx(
    r"\b(my|last|latest|recent|previous|past|all|current)\s+orders?\b|\borders\b|\btrack(ing)?\b|\bstatus\b"
    r"|\bshipped\b|\bdelivered\b|\bparcel\b|\bpackage\b|\bwhere is\b|\bshipment\b|\bdispatched\b"
)
ORDER_WEAK = _rx(r"\border\b")
ORDER_ID = (_rx(r"\border\s*(?:no|number|id)?\s*#?\s*(\d{1,9})\b"), _rx(r"#\s*(\d{1,9})\b"))
HOW_TO_ORDER = _rx(r"\bhow (do|can|to|should|would) (i |we )?(place|make|buy|order|purchase|checkout|shop)\b")
PAYMENTS = _rx(
    r"\b(pay|paying|payment|payments|upi|cards?|credit card|debit card|net ?banking|cod|cash on delivery|emi"
    r"|gpay|google pay|phonepe|paytm|bhim)\b"
)
SHIPPING = _rx(r"\b(shipping|delivery|deliver|dispatch|courier|how long|pincode|ship to)\b")
WALLET = _rx(r"\b(wallet|balance|top ?up|add money|load money)\b")
CART = _rx(r"\b(cart|basket|checkout)\b")
ADD_TO_CART = _rx(r"\badd\b.*\b(cart|basket)\b")
WISHLIST = _rx(r"\b(wishlist|wish list|saved items?|favou?rites?)\b")
COUPONS = _rx(r"\b(coupons?|offers?|discounts?|promo(code)?s?|deals?|vouchers?|codes?|sale)\b")
ACCOUNT = _rx(
    r"\b(password|log ?in|sign ?up|register|account|profile|address(es)?|email|phone number|mobile number|log ?out)\b"
)
SELLER_STATS = _rx(
    r"\b(sales|sold|revenue|earnings?|stats|statistics|dashboard|performance|low stock|stock|inventory|pending"
    r"|payouts?|my products|listings?|business|summary|store)\b"
)
SELL = _rx(r"\b(sell|selling|seller|vendor|merchant|open a (shop|store)|become a)\b")
CONTACT = _rx(r"\b(contact|support|customer care|customer service|human|agent|complain(t)?|helpline|talk to|call)\b")
CATEGORIES = _rx(r"\b(categories|category|departments|what do you (sell|have)|what can i buy)\b")
TRENDING = _rx(r"\b(trending|popular|bestsellers?|best sellers?|recommend(ation)?s?|suggest(ion)?s?|what's hot|top products|hot)\b")
SEARCH_VERBS = _rx(r"\b(show|find|search|looking|look for|need|want|buy|get|price|cost|do you have|dikhao|chahiye)\b")

# ---------------------------------------------------------------------------
# Product search vocabulary
# ---------------------------------------------------------------------------

STOPWORDS = {
    "i", "me", "my", "we", "us", "our", "you", "your", "u", "ur", "a", "an", "the", "is", "are", "am", "be", "was",
    "to", "of", "for", "in", "on", "at", "by", "with", "and", "or", "any", "some", "something", "anything", "show",
    "find", "search", "look", "looking", "get", "give", "need", "needed", "want", "wanna", "buy", "purchase",
    "please", "pls", "plz", "can", "could", "would", "will", "do", "does", "have", "has", "got", "there", "what",
    "what's", "which", "who", "how", "much", "many", "price", "prices", "cost", "costs", "rate", "item", "items",
    "product", "products", "stuff", "thing", "things", "option", "options", "available", "list", "all", "rs", "inr",
    "rupee", "rupees", "one", "ones", "also", "like", "similar", "kind", "type", "types", "range", "between", "from",
    "that", "this", "these", "those", "it", "its", "it's", "i'm", "im", "hi", "hello", "hey", "recommend",
    "suggest", "gift", "gifts", "idea", "ideas", "for", "under", "below", "above", "over", "less", "more", "than",
    "upto", "up", "within", "around", "about", "near", "budget", "only", "just", "add", "cart", "basket", "into",
    "mujhe", "kuch", "dikhao", "chahiye", "koi", "hai", "ka", "ki", "ke", "please", "tell", "know", "let", "see",
    "shop", "shopping", "store", "online", "sell", "sold", "under", "me", "stock", "in", "instock", "should", "good",
    "help", "menu", "features", "commands", "assist", "assistance", "today", "today's", "now", "right", "currently",
    "order", "orders", "ordering", "place", "get", "bring",
}
SORT_ASC = {"cheap", "cheapest", "cheaper", "lowest", "affordable", "inexpensive", "economical", "sasta", "low"}
SORT_DESC = {"expensive", "costliest", "costly", "premium", "luxury", "highest", "priciest", "high-end", "pricey"}
SORT_RATING = {"best", "top", "rated", "rating", "ratings", "popular", "top-rated", "recommended", "finest", "famous",
               "trending", "bestseller", "bestsellers", "nice", "great"}
SORT_NEW = {"new", "newest", "latest", "recent", "arrivals", "arrival"}
SORT_LABELS = {
    "price_asc": "cheapest first",
    "price_desc": "premium picks first",
    "rating": "top rated first",
    "newest": "newest first",
}

# Words that name a category outright (used as a hard filter) ...
CATEGORY_STRONG: dict[Category, tuple[str, ...]] = {
    Category.ELECTRONICS: ("electronics", "electronic", "gadgets", "gadget"),
    Category.FASHION: ("fashion", "clothing", "clothes", "apparel"),
    Category.HOME_KITCHEN: ("home & kitchen", "home and kitchen", "kitchen", "home"),
    Category.BOOKS: ("books", "book"),
    Category.BEAUTY: ("beauty", "cosmetics", "skincare"),
    Category.SPORTS: ("sports", "sport", "fitness"),
    Category.TOYS: ("toys", "toy"),
    Category.GROCERY: ("grocery", "groceries"),
}
# ... and words that merely hint at one (used as a fallback when no product name matches).
CATEGORY_HINTS: dict[Category, tuple[str, ...]] = {
    Category.ELECTRONICS: ("phone", "phones", "mobile", "mobiles", "smartphone", "headphone", "headphones", "earphone",
                           "earphones", "earbuds", "headset", "laptop", "tablet", "tv", "television", "camera",
                           "speaker", "charger", "smartwatch", "watch"),
    Category.FASHION: ("kurta", "saree", "sari", "shirt", "tshirt", "t-shirt", "dress", "jeans", "shoes", "footwear",
                       "ethnic", "wear", "jacket", "kurti"),
    Category.HOME_KITCHEN: ("cooker", "flask", "bottle", "utensil", "utensils", "appliance", "appliances", "decor",
                            "furniture", "cookware", "pan"),
    Category.BOOKS: ("novel", "novels", "reading", "author", "paperback", "read"),
    Category.BEAUTY: ("makeup", "cosmetic", "facewash", "face wash", "shampoo", "cream", "grooming", "skin"),
    Category.SPORTS: ("gym", "yoga", "cricket", "football", "workout", "exercise", "outdoor", "bat"),
    Category.TOYS: ("game", "games", "board game", "kids", "kid", "children", "child", "puzzle"),
    Category.GROCERY: ("food", "dal", "pulses", "rice", "atta", "snacks", "staples"),
}
_PHONE = ("phone", "mobile", "smartphone", "5g", "redmi", "samsung", "iphone", "oneplus", "realme", "vivo", "oppo", "galaxy")
_AUDIO = ("headphone", "earphone", "headset", "earbud", "rockerz", "boat")
SYNONYMS: dict[str, tuple[str, ...]] = {
    "phone": _PHONE, "mobile": _PHONE, "smartphone": _PHONE,
    "headphone": _AUDIO, "earphone": _AUDIO, "earbud": _AUDIO, "headset": _AUDIO,
    "saree": ("saree", "sari"), "sari": ("saree", "sari"),
    "game": ("game", "monopoly", "puzzle"),
    "cooker": ("cooker", "pressure"),
    "bottle": ("bottle", "flask", "thermos"), "flask": ("flask", "bottle", "thermos"),
    "facewash": ("face wash", "facewash", "cleanser"),
    "dal": ("dal", "pulse", "lentil"),
}

_AMT = r"(?:rs\s*|inr\s*|rupees?\s*)?(\d+(?:\.\d+)?)(?:\s*(k|thousand|lakhs?|lacs?)\b)?(?:\s*(?:rs|rupees?|inr)\b)?"
PRICE_RANGE = (
    _rx(rf"\bbetween\s+{_AMT}\s+(?:and|to|-)\s+{_AMT}"),
    _rx(rf"(?:\bfrom\s+)?{_AMT}\s*(?:-|\bto\b)\s*{_AMT}"),
)
PRICE_MAX = _rx(
    rf"\b(?:under|below|less than|lesser than|cheaper than|lower than|upto|up to|within|max(?:imum)?|at most"
    rf"|not more than|no more than|budget(?: of| is)?)\s+{_AMT}"
)
PRICE_MIN = _rx(
    rf"\b(?:above|over|more than|greater than|higher than|min(?:imum)?|at least|starting(?: from| at)?|from)\s+{_AMT}"
)
PRICE_AROUND = _rx(rf"\b(?:around|about|approx(?:imately)?|near|roughly)\s+{_AMT}")


MAX_AMOUNT = Decimal(1_000_000_000)  # keeps absurd inputs ("under 9999…") from overflowing money formatting


def _amount(number: str, unit: str | None) -> Decimal | None:
    try:
        value = Decimal(number)
    except InvalidOperation:
        return None
    if unit in ("k", "thousand"):
        value *= 1000
    elif unit and unit.startswith(("lakh", "lac")):
        value *= 100000
    return min(value, MAX_AMOUNT)


@dataclass
class SearchQuery:
    raw_keywords: list[str] = field(default_factory=list)  # as typed, for display
    stems: list[str] = field(default_factory=list)
    groups: list[tuple[str, ...]] = field(default_factory=list)  # one tuple of terms per keyword
    category: Category | None = None
    category_strong: bool = False
    min_price: Decimal | None = None
    max_price: Decimal | None = None
    sort: str | None = None
    in_stock: bool = False

    @property
    def has_signal(self) -> bool:
        return bool(self.groups or self.category or self.min_price or self.max_price or self.sort)


def parse_search(text: str) -> SearchQuery:
    q = SearchQuery()

    def take(pattern: re.Pattern[str]) -> re.Match[str] | None:
        nonlocal text
        match = pattern.search(text)
        if match:
            text = (text[: match.start()] + " " + text[match.end():]).strip()
        return match

    for pattern in PRICE_RANGE:
        match = take(pattern)
        if match:
            n1, u1, n2, u2 = match.groups()
            lo, hi = _amount(n1, u1 or u2), _amount(n2, u2)
            if lo is not None and hi is not None:
                q.min_price, q.max_price = min(lo, hi), max(lo, hi)
            break
    if q.max_price is None and (match := take(PRICE_MAX)):
        q.max_price = _amount(*match.groups())
    if q.min_price is None and (match := take(PRICE_MIN)):
        q.min_price = _amount(*match.groups())
    if q.min_price is None and q.max_price is None and (match := take(PRICE_AROUND)):
        mid = _amount(*match.groups())
        if mid is not None:
            q.min_price, q.max_price = (mid * Decimal("0.75")).quantize(Decimal("1")), (mid * Decimal("1.25")).quantize(Decimal("1"))

    if re.search(r"\bin\s*stock\b|\bavailable now\b", text):
        q.in_stock = True

    words = set(_tokens(text))
    if words & SORT_ASC:
        q.sort = "price_asc"
    elif words & SORT_DESC and not words & {"rated", "rating", "ratings"}:
        q.sort = "price_desc"
    elif words & SORT_RATING:
        q.sort = "rating"
    elif words & SORT_NEW:
        q.sort = "newest"

    strong_words: set[str] = set()
    for category, names in CATEGORY_STRONG.items():
        for name in names:
            if re.search(rf"\b{re.escape(name)}\b", text):
                q.category, q.category_strong = category, True
                strong_words.update(_tokens(name))
                break
        if q.category:
            break
    if q.category is None:
        for category, hints in CATEGORY_HINTS.items():
            if any(re.search(rf"\b{re.escape(h)}\b", text) for h in hints):
                q.category = category
                break

    ignore = STOPWORDS | SORT_ASC | SORT_DESC | SORT_RATING | SORT_NEW | strong_words | GREETING_WORDS
    seen: set[str] = set()
    for token in _tokens(text):
        if token in ignore or len(token) < 2 or (token.isdigit() and len(token) < 2):
            continue
        stem = _stem(token)
        if stem in seen:
            continue
        seen.add(stem)
        q.raw_keywords.append(token)
        q.stems.append(stem)
        q.groups.append(SYNONYMS.get(stem, (stem,)))
    q.raw_keywords, q.stems, q.groups = q.raw_keywords[:6], q.stems[:6], q.groups[:6]
    if q.min_price is not None and q.max_price is not None and q.min_price > q.max_price:
        q.min_price, q.max_price = q.max_price, q.min_price
    return q


def _live_filters() -> list:
    return [Product.is_active.is_(True), Product.is_blocked.is_(False)]


def _price_filters(q: SearchQuery) -> list:
    filters = []
    if q.min_price is not None:
        filters.append(Product.price >= q.min_price)
    if q.max_price is not None:
        filters.append(Product.price <= q.max_price)
    if q.in_stock:
        filters.append(Product.stock > 0)
    return filters


def _sort_key(sort: str | None):
    def key(p: Product):
        out = 1 if p.stock <= 0 else 0
        if sort == "price_asc":
            return (out, p.price, -p.id)
        if sort == "price_desc":
            return (out, -p.price, -p.id)
        if sort == "newest":
            return (out, -p.id)
        return (out, -(p.rating_avg or 0), -(p.rating_count or 0), -p.id)

    return key


def _score(product: Product, groups: list[tuple[str, ...]]) -> tuple[int, int]:
    """(keywords matched, weighted score) using word-prefix matches: name 3, category 2, description 1."""
    name, category, desc = product.name.lower(), product.category.lower(), (product.description or "").lower()
    matched = score = 0
    for terms in groups:
        best = 0
        for term in terms:
            pattern = rf"\b{re.escape(term)}"
            if re.search(pattern, name):
                best = 3
                break
            if re.search(pattern, category):
                best = max(best, 2)
            elif re.search(pattern, desc):
                best = max(best, 1)
        if best:
            matched += 1
            score += best
    return matched, score


def search_products(db: Session, q: SearchQuery) -> tuple[list[Product], int, bool]:
    """Returns (top products, total matches, used_category_fallback)."""
    base = _live_filters() + _price_filters(q)
    if q.category and q.category_strong:
        base.append(Product.category == q.category.value)

    if q.groups:
        terms = list(dict.fromkeys(t for group in q.groups for t in group))[:16]
        likes = []
        for term in terms:
            like = f"%{escape_like(term)}%"
            likes += [
                Product.name.ilike(like, escape="\\"),
                Product.description.ilike(like, escape="\\"),
                Product.category.ilike(like, escape="\\"),
            ]
        candidates = db.scalars(select(Product).where(*base, or_(*likes)).limit(MAX_CANDIDATES)).all()
        scored = [(p, *_score(p, q.groups)) for p in candidates]
        scored = [s for s in scored if s[1] > 0]
        if scored:
            sort_key = _sort_key(q.sort)
            if q.sort:
                scored.sort(key=lambda s: (-s[1], sort_key(s[0]), -s[2]))
            else:
                scored.sort(key=lambda s: (-s[1], -s[2], sort_key(s[0])))
            return [s[0] for s in scored[:MAX_PRODUCTS]], len(scored), False
        if not q.category:
            return [], 0, False
        # Nothing matched by name – fall back to the hinted category.
        base = _live_filters() + _price_filters(q) + [Product.category == q.category.value]
        fallback = True
    else:
        if q.category:
            base.append(Product.category == q.category.value)
        fallback = False

    total = db.scalar(select(func.count(Product.id)).where(*base)) or 0
    order = {
        "price_asc": (Product.price.asc(), Product.id.desc()),
        "price_desc": (Product.price.desc(), Product.id.desc()),
        "newest": (Product.created_at.desc(), Product.id.desc()),
    }.get(q.sort or "", (Product.rating_avg.desc(), Product.rating_count.desc(), Product.id.desc()))
    items = db.scalars(select(Product).where(*base).order_by((Product.stock <= 0).asc(), *order).limit(MAX_PRODUCTS)).all()
    return list(items), total, fallback


def trending_products(db: Session, limit: int = MAX_PRODUCTS) -> list[Product]:
    sold = (
        select(OrderItem.product_id, func.sum(OrderItem.quantity).label("units"))
        .where(OrderItem.status.not_in([ItemStatus.CANCELLED, ItemStatus.RETURNED]))
        .group_by(OrderItem.product_id)
        .subquery()
    )
    return list(
        db.scalars(
            select(Product)
            .outerjoin(sold, sold.c.product_id == Product.id)
            .where(*_live_filters(), Product.stock > 0)
            .order_by(func.coalesce(sold.c.units, 0).desc(), Product.rating_avg.desc(), Product.id.desc())
            .limit(limit)
        ).all()
    )


# ---------------------------------------------------------------------------
# Replies
# ---------------------------------------------------------------------------


@dataclass
class Reply:
    intent: str
    text: str
    products: list[Product] = field(default_factory=list)
    orders: list[Order] = field(default_factory=list)
    actions: list[tuple[str, str]] = field(default_factory=list)
    suggestions: list[str] | None = None
    weak: bool = False  # a best-effort guess (e.g. category picks instead of an exact match)


STATUS_TEXT = {
    OrderStatus.PLACED: "placed and waiting to be shipped",
    OrderStatus.PROCESSING: "on its way",
    OrderStatus.COMPLETED: "completed",
    OrderStatus.CANCELLED: "cancelled",
}
ITEM_STATUS_TEXT = {
    ItemStatus.PLACED: "Placed",
    ItemStatus.SHIPPED: "Shipped",
    ItemStatus.DELIVERED: "Delivered",
    ItemStatus.CANCELLED: "Cancelled",
    ItemStatus.RETURNED: "Returned",
}
RETURN_STATUS_TEXT = {
    ReturnStatus.REQUESTED: "waiting for the seller's review",
    ReturnStatus.APPROVED: "approved and refunded",
    ReturnStatus.REJECTED: "declined by the seller",
}


def default_suggestions(user: User | None) -> list[str]:
    if user is None:
        return ["Trending products", "Today's offers", "Phones under 20k", "Return policy"]
    if user.role == UserRole.SELLER:
        return ["My sales summary", "Low stock items", "Pending returns", "How do payouts work?"]
    if user.role == UserRole.ADMIN:
        return ["Trending products", "Today's offers", "Payment options", "Return policy"]
    return ["Track my order", "What's in my cart?", "Wallet balance", "Today's offers"]


def _login_required(intent: str, what: str) -> Reply:
    return Reply(
        intent,
        f"Please log in to {what}. It only takes a moment, and new customers get a "
        f"{_inr(settings.initial_wallet_balance)} wallet welcome bonus.",
        actions=[("Log in", "/login"), ("Create account", "/signup")],
    )


def _greet(user: User | None) -> Reply:
    name = _first_name(user)
    hello = f"Hi {name}!" if name else "Hi there!"
    if user and user.role == UserRole.SELLER:
        body = "I can summarise your sales, flag low-stock products and pending returns, or answer questions about selling on ShopKart."
    else:
        body = (
            "I can find products for you, track orders, check your cart and wallet, share the latest offers and "
            "answer questions about payments, delivery and returns."
        )
    return Reply("greeting", f"{hello} I'm **{BOT_NAME}**, your ShopKart assistant. {body}\nWhat can I do for you today?")


def _help(user: User | None) -> Reply:
    lines = [
        "Here's what I can help with:",
        '• **Find products** – try "headphones under 2000" or "top rated books"',
        '• **Track orders** – "where is my order?" or "order #12"',
        '• **Wallet & cart** – "wallet balance", "what\'s in my cart?"',
        '• **Offers** – "any coupons today?"',
        "• **Help topics** – payments, delivery, returns, refunds, cancellations and your account",
    ]
    if user and user.role == UserRole.SELLER:
        lines.insert(1, '• **Your store** – "sales summary", "low stock items", "pending returns"')
    return Reply("help", "\n".join(lines))


def _order_card(order: Order) -> ChatOrder:
    names = [i.product_name for i in order.items]
    headline = names[0] if names else f"Order #{order.id}"
    if len(names) > 1:
        headline += f" + {len(names) - 1} more"
    return ChatOrder(
        id=order.id,
        status=order.status,
        payment_status=order.payment_status,
        total_amount=order.total_amount,
        item_count=sum(i.quantity for i in order.items),
        headline=headline,
        latest_update=order.events[-1].message if order.events else None,
        created_at=order.created_at,
    )


def _own_order(db: Session, user: User, order_id: int) -> Order | None:
    order = db.get(Order, order_id)
    return order if order is not None and order.buyer_id == user.id else None


def _cancellable(order: Order) -> bool:
    return order.status == OrderStatus.PLACED and all(
        i.status in (ItemStatus.PLACED, ItemStatus.CANCELLED) for i in order.items
    )


def _returnable(item: OrderItem, now: datetime) -> bool:
    ends = item.return_window_ends
    return item.status == ItemStatus.DELIVERED and item.return_request is None and ends is not None and now <= ends


def _refund_destination(order: Order) -> str:
    if order.payment_method in (PaymentMethod.WALLET, PaymentMethod.COD):
        return "your ShopKart wallet"
    return f"{order.payment_summary or 'the original payment method'} (5-7 business days)"


def _order_detail(order: Order) -> Reply:
    now = datetime.now(timezone.utc)
    lines = [f"Order **#{order.id}** ({_day(order.created_at)}) is **{STATUS_TEXT[order.status]}**."]
    for item in order.items[:6]:
        lines.append(f"• {item.quantity} × {item.product_name} – {ITEM_STATUS_TEXT[item.status]}")
    lines.append(f"Total {_inr(order.total_amount)} · {order.payment_summary or order.payment_method.value}")
    if order.events:
        lines.append(f"Latest update: {order.events[-1].message}")
    if _cancellable(order):
        lines.append("It hasn't shipped yet, so you can still cancel it from the order page.")
    returnable = [i for i in order.items if _returnable(i, now)]
    if returnable:
        until = _day(min(i.return_window_ends for i in returnable))
        lines.append(f"Not happy with something? You can request a return until **{until}**.")
    actions = [("View order", f"/orders/{order.id}")]
    if order.status != OrderStatus.CANCELLED:
        actions.append(("Invoice", f"/orders/{order.id}/invoice"))
    return Reply("order_detail", "\n".join(lines), orders=[order], actions=actions)


def _orders(db: Session, user: User | None, order_id: int | None) -> Reply:
    if user is None:
        return _login_required("orders", "track your orders")
    if user.role == UserRole.ADMIN:
        return Reply("orders", "As an admin you can view and manage every order in the admin console.",
                     actions=[("Open orders", "/admin/orders")])
    if user.role == UserRole.SELLER:
        stats = seller_stats(seller=user, db=db)
        return Reply(
            "orders",
            f"You have **{stats.pending_items}** order item(s) waiting to be shipped or delivered.",
            actions=[("Manage orders", "/seller/orders")],
        )
    if order_id is not None:
        order = _own_order(db, user, order_id)
        if order is None:
            return Reply("order_detail", f"I couldn't find order #{order_id} in your account. Please check the number.",
                         actions=[("My orders", "/orders")])
        return _order_detail(order)

    orders = db.scalars(
        select(Order).where(Order.buyer_id == user.id).order_by(Order.created_at.desc(), Order.id.desc()).limit(3)
    ).all()
    if not orders:
        return Reply("orders", "You haven't placed any orders yet. Here are some popular picks to get you started:",
                     products=trending_products(db), actions=[("Start shopping", "/")])
    active = db.scalar(
        select(func.count(Order.id)).where(
            Order.buyer_id == user.id, Order.status.in_([OrderStatus.PLACED, OrderStatus.PROCESSING])
        )
    ) or 0
    on_way = f"You have **{active}** active order{'s' if active != 1 else ''}. " if active else ""
    return Reply(
        "orders",
        f"{on_way}Here {'is your latest order' if len(orders) == 1 else 'are your latest orders'}. "
        "Ask me about any of them, e.g. \"order #" + str(orders[0].id) + '".',
        orders=list(orders),
        actions=[("All orders", "/orders")],
    )


def _cancel(db: Session, user: User | None, order_id: int | None) -> Reply:
    policy = (
        "You can cancel an order any time **before it ships**: open the order and tap **Cancel order**. "
        "Wallet payments are refunded to your wallet instantly, UPI/card/net banking refunds go back to the "
        "original method in 5-7 business days, and nothing is charged for Cash on Delivery orders."
    )
    if user is None or user.role != UserRole.CUSTOMER:
        return Reply("cancel", policy, actions=[] if user else [("Log in", "/login")])
    if order_id is not None:
        order = _own_order(db, user, order_id)
        if order is None:
            return Reply("cancel", f"I couldn't find order #{order_id} in your account.", actions=[("My orders", "/orders")])
        if order.status == OrderStatus.CANCELLED:
            text = f"Order #{order.id} is already cancelled."
        elif _cancellable(order):
            text = (
                f"Good news – order #{order.id} hasn't shipped yet, so you can cancel it. Open the order and tap "
                f"**Cancel order**. The refund goes to {_refund_destination(order)}."
            )
            if order.payment_method == PaymentMethod.COD:
                text = f"Order #{order.id} hasn't shipped yet. Open it and tap **Cancel order** – nothing was charged as it's Cash on Delivery."
        else:
            text = (
                f"Order #{order.id} has already shipped, so it can't be cancelled any more. Once it's delivered you "
                f"can request a return within {RETURN_WINDOW_DAYS} days."
            )
        return Reply("cancel", text, orders=[order], actions=[("View order", f"/orders/{order.id}")])

    open_orders = [
        o for o in db.scalars(
            select(Order).where(Order.buyer_id == user.id, Order.status == OrderStatus.PLACED)
            .order_by(Order.created_at.desc(), Order.id.desc()).limit(10)
        ).all() if _cancellable(o)
    ][:3]
    if open_orders:
        return Reply("cancel", policy + "\nThese orders can still be cancelled:", orders=open_orders,
                     actions=[("My orders", "/orders")])
    return Reply("cancel", policy + "\nRight now you don't have any orders that can be cancelled.",
                 actions=[("My orders", "/orders")])


def _returns(db: Session, user: User | None) -> Reply:
    policy = (
        f"You can return delivered items within **{RETURN_WINDOW_DAYS} days** of delivery: open the order, pick the "
        "item and tap **Request return**. Once the seller approves, the amount you paid for it is refunded – to your "
        "ShopKart wallet for Wallet/COD orders, or to the original UPI/card/net banking method in 5-7 business days."
    )
    if user is None:
        return Reply("returns", policy, actions=[("Log in", "/login")])
    if user.role == UserRole.SELLER:
        stats = seller_stats(seller=user, db=db)
        return Reply(
            "returns",
            f"You have **{stats.pending_returns}** return request(s) waiting for your decision. Approving refunds "
            "the buyer, restocks the product and deducts the earnings for that item.",
            actions=[("Review returns", "/seller/returns")],
        )
    if user.role != UserRole.CUSTOMER:
        return Reply("returns", policy)

    lines = [policy]
    requests = db.scalars(
        select(ReturnRequest).where(ReturnRequest.buyer_id == user.id)
        .order_by(ReturnRequest.created_at.desc(), ReturnRequest.id.desc()).limit(3)
    ).all()
    if requests:
        lines.append("\nYour recent return requests:")
        for r in requests:
            refund = f" ({_inr(r.refund_amount)})" if r.status == ReturnStatus.APPROVED else ""
            lines.append(f"• {r.item.product_name} (order #{r.order_id}) – {RETURN_STATUS_TEXT[r.status]}{refund}")

    now = datetime.now(timezone.utc)
    eligible = db.scalars(
        select(OrderItem).join(Order)
        .where(Order.buyer_id == user.id, OrderItem.status == ItemStatus.DELIVERED)
        .order_by(OrderItem.delivered_at.desc(), OrderItem.id.desc()).limit(20)
    ).all()
    eligible = [i for i in eligible if _returnable(i, now)][:3]
    actions: list[tuple[str, str]] = []
    if eligible:
        lines.append("\nItems you can still return:")
        for item in eligible:
            lines.append(f"• {item.product_name} (order #{item.order_id}) – until {_day(item.return_window_ends)}")
            if len(actions) < 3 and all(a[1] != f"/orders/{item.order_id}" for a in actions):
                actions.append((f"Order #{item.order_id}", f"/orders/{item.order_id}"))
    actions.append(("My orders", "/orders"))
    return Reply("returns", "\n".join(lines), actions=actions)


def _shipping() -> Reply:
    return Reply(
        "shipping",
        "Delivery is **free** on every order across India. Sellers usually ship within 1-2 days, and you can follow "
        "each step (Placed → Shipped → Delivered) in the order's tracking timeline. You'll also get a notification "
        "whenever the status changes.",
        actions=[("Track my orders", "/orders")],
    )


def _how_to_order(user: User | None) -> Reply:
    steps = [
        "Ordering takes less than a minute:",
        "1. Find a product and tap **Add to cart**",
        "2. Open the cart, pick a saved address (or type one) and apply a coupon if you have one",
        "3. Choose Wallet, UPI, card, net banking or Cash on Delivery and tap **Place order**",
        "You can track the order and download the invoice from **My Orders**.",
    ]
    actions = [("Browse products", "/")] if user else [("Create account", "/signup"), ("Browse products", "/")]
    return Reply("how_to_order", "\n".join(steps), actions=actions)


def _wallet(db: Session, user: User | None) -> Reply:
    if user is None:
        return _login_required("wallet", "see your wallet")
    if user.role == UserRole.ADMIN:
        return Reply("wallet", "Admin accounts don't have a wallet. You can credit or debit user wallets from the admin console.",
                     actions=[("Manage users", "/admin/users")])
    lines = [f"Your ShopKart wallet balance is **{_inr(user.wallet_balance)}**."]
    txns = db.scalars(
        select(WalletTransaction).where(WalletTransaction.user_id == user.id)
        .order_by(WalletTransaction.created_at.desc(), WalletTransaction.id.desc()).limit(3)
    ).all()
    if txns:
        lines.append("Recent activity:")
        for t in txns:
            sign = "+" if t.type.value == "credit" else "−"
            lines.append(f"• {sign}{_inr(t.amount)} – {t.description} ({_day(t.created_at)})")
    if user.role == UserRole.SELLER:
        lines.append("Your earnings are credited here as soon as an item is marked delivered.")
    else:
        lines.append("You can add money with UPI, card or net banking and pay for orders in one tap.")
    return Reply("wallet", "\n".join(lines), actions=[("Open wallet", "/wallet")])


def _best_coupon(db: Session, user: User, subtotal: Decimal) -> tuple[str, Decimal] | None:
    best: tuple[str, Decimal] | None = None
    for coupon in db.scalars(select(Coupon).where(Coupon.is_active.is_(True))).all():
        if not coupon_is_live(coupon):
            continue
        try:
            _, discount = quote_coupon(db, coupon.code, user.id, subtotal)
        except HTTPException:
            continue
        if best is None or discount > best[1]:
            best = (coupon.code, discount)
    return best


def _cart(db: Session, user: User | None) -> Reply:
    if user is None:
        return _login_required("cart", "see your cart")
    if user.role != UserRole.CUSTOMER:
        return Reply("cart", "Only customer accounts have a shopping cart.")
    items = db.scalars(select(CartItem).where(CartItem.user_id == user.id).order_by(CartItem.created_at, CartItem.id)).all()
    if not items:
        return Reply("cart", "Your cart is empty right now. Here are some popular picks you might like:",
                     products=trending_products(db), actions=[("Start shopping", "/")])
    live = [i for i in items if i.product.is_active and not i.product.is_blocked]
    subtotal = sum((i.subtotal for i in live), start=Decimal("0"))
    count = sum(i.quantity for i in items)
    lines = [f"You have **{count}** item{'s' if count != 1 else ''} in your cart:"]
    for i in items[:5]:
        note = ""
        if not (i.product.is_active and not i.product.is_blocked):
            note = " (no longer available)"
        elif i.quantity > i.product.stock:
            note = f" (only {i.product.stock} left)"
        lines.append(f"• {i.quantity} × {i.product.name} – {_inr(i.subtotal)}{note}")
    if len(items) > 5:
        lines.append(f"• …and {len(items) - 5} more")
    lines.append(f"Subtotal: **{_inr(subtotal)}** (free delivery)")
    if subtotal > 0 and (best := _best_coupon(db, user, subtotal)):
        lines.append(f"Tip: apply **{best[0]}** at checkout to save {_inr(best[1])}.")
    return Reply("cart", "\n".join(lines), actions=[("Go to cart", "/cart")])


def _wishlist(db: Session, user: User | None) -> Reply:
    if user is None:
        return _login_required("wishlist", "see your wishlist")
    if user.role != UserRole.CUSTOMER:
        return Reply("wishlist", "Only customer accounts have a wishlist.")
    items = db.scalars(
        select(WishlistItem).where(WishlistItem.user_id == user.id).order_by(WishlistItem.created_at.desc())
    ).all()
    products = [w.product for w in items if w.product.is_active and not w.product.is_blocked]
    if not products:
        return Reply("wishlist", "Your wishlist is empty. Tap the heart on any product to save it for later.",
                     actions=[("Browse products", "/")])
    return Reply(
        "wishlist",
        f"You have **{len(products)}** saved item{'s' if len(products) != 1 else ''}. Here are the latest:",
        products=products[:MAX_PRODUCTS],
        actions=[("Open wishlist", "/wishlist")],
    )


def _coupons(db: Session, user: User | None) -> Reply:
    coupons = [
        c for c in db.scalars(
            select(Coupon).where(Coupon.is_active.is_(True)).order_by(Coupon.min_order_amount, Coupon.id)
        ).all() if coupon_is_live(c)
    ]
    if not coupons:
        return Reply("coupons", "There are no coupons running right now – check back soon!", actions=[("Browse products", "/")])
    is_customer = user is not None and user.role == UserRole.CUSTOMER
    lines = ["Here are today's offers:"]
    for c in coupons[:6]:
        used = ""
        if is_customer:
            times = db.scalar(
                select(func.count(Order.id)).where(Order.buyer_id == user.id, Order.coupon_code == c.code)
            ) or 0
            if times >= c.per_user_limit:
                used = " _(already used)_"
        desc = c.description or (f"{_plain(c.value)}% off" if c.discount_type.value == "percent" else f"{_inr(c.value)} off")
        lines.append(f"• **{c.code}** – {desc}{used}")
    actions = [("Shop now", "/")]
    if is_customer:
        subtotal = sum(
            (i.subtotal for i in db.scalars(select(CartItem).where(CartItem.user_id == user.id)).all()
             if i.product.is_active and not i.product.is_blocked),
            start=Decimal("0"),
        )
        if subtotal > 0:
            best = _best_coupon(db, user, subtotal)
            if best:
                lines.append(f"Best for your current cart: **{best[0]}** saves you {_inr(best[1])}.")
            actions = [("Go to cart", "/cart")]
    lines.append("Apply a code in your cart before placing the order.")
    return Reply("coupons", "\n".join(lines), actions=actions)


def _payments() -> Reply:
    return Reply(
        "payments",
        "\n".join([
            "You can pay with:",
            "• **ShopKart Wallet** – instant, and refunds come back instantly",
            "• **UPI** – Google Pay, PhonePe, Paytm, BHIM or any UPI ID",
            "• **Credit / Debit card** – Visa, Mastercard, RuPay and Amex",
            "• **Net Banking** – SBI, HDFC, ICICI, Axis, Kotak and more",
            f"• **Cash on Delivery** – for orders up to {_inr(settings.cod_max_amount)}",
            "Card numbers and CVVs are never stored. (Payments on this demo store are simulated – no real money moves.)",
        ]),
    )


def _account(user: User | None, text: str) -> Reply:
    if user is None:
        return Reply(
            "account",
            "Create a free account in seconds – choose **Customer** to shop or **Seller** to open your own store. "
            f"Customers get a {_inr(settings.initial_wallet_balance)} wallet welcome bonus.",
            actions=[("Sign up", "/signup"), ("Log in", "/login")],
        )
    if "password" in text:
        body = "You can change your password in **Settings → Change password**. You'll need your current password."
    elif re.search(r"\baddress", text):
        body = "Manage up to 10 saved delivery addresses (and pick a default) in **Settings → Address book**."
    else:
        body = "You can update your name, phone number, address and password from **Settings**."
    return Reply("account", body, actions=[("Open settings", "/settings")])


def _sell(user: User | None) -> Reply:
    if user and user.role == UserRole.SELLER:
        return Reply(
            "sell",
            "You're already selling on ShopKart! Add or edit listings from **My Products** and ship new orders from "
            'the **Orders** page. Ask me for a "sales summary" any time.',
            actions=[("My products", "/seller/products"), ("Dashboard", "/seller")],
        )
    text = (
        "Anyone can sell on ShopKart! Sign up as a **Seller** with your store name, list products with photos, price "
        "and stock, and ship orders from your seller dashboard. Your earnings are credited to your wallet as soon as "
        "an item is delivered."
    )
    return Reply("sell", text, actions=[] if user else [("Become a seller", "/signup")])


def _contact(user: User | None) -> Reply:
    text = (
        "I'm a virtual assistant, but I can sort out most things right here – order status, cancellations, returns, "
        "refunds, wallet and payments. For anything about a specific order, open it from **My Orders**: the seller is "
        "notified of every cancellation and return request, and updates show up in your notifications."
    )
    actions = [("My orders", "/orders"), ("Notifications", "/notifications")] if user else [("Log in", "/login")]
    return Reply("contact", text, actions=actions)


def _categories(db: Session) -> Reply:
    rows = db.execute(
        select(Product.category, func.count(Product.id)).where(*_live_filters()).group_by(Product.category)
    ).all()
    counts = {name: n for name, n in rows}
    names = [c.value for c in Category if counts.get(c.value)]
    if not names:
        return Reply("categories", "The store doesn't have any products listed yet.")
    lines = ["We have products in these categories:"]
    lines += [f"• {name} ({counts[name]})" for name in names]
    return Reply("categories", "\n".join(lines), suggestions=[f"Show {n}" for n in names[:4]])


def _seller_summary(db: Session, user: User, text: str) -> Reply:
    if re.search(r"\b(payouts?|earnings?|paid)\b", text) and not re.search(r"\b(summary|stats|sales)\b", text):
        return Reply(
            "seller_payouts",
            f"Earnings are credited to your ShopKart wallet automatically when you mark an item **Delivered**. "
            f"Your current balance is **{_inr(user.wallet_balance)}**. If a return is approved, that item's earnings "
            "are deducted again.",
            actions=[("Open wallet", "/wallet")],
        )
    if re.search(r"\b(low stock|stock|inventory|restock)\b", text):
        low = db.scalars(
            select(Product).where(
                Product.seller_id == user.id, Product.is_active.is_(True), Product.stock <= LOW_STOCK_THRESHOLD
            ).order_by(Product.stock, Product.id).limit(MAX_PRODUCTS)
        ).all()
        if not low:
            return Reply("seller_stock", f"All your live products have more than {LOW_STOCK_THRESHOLD} units in stock.",
                         actions=[("My products", "/seller/products")])
        return Reply(
            "seller_stock",
            f"These products are running low (≤ {LOW_STOCK_THRESHOLD} units). Restock them from **My Products**:",
            products=list(low),
            actions=[("My products", "/seller/products")],
        )
    stats = seller_stats(seller=user, db=db)
    lines = [
        f"Here's how **{user.store_name or user.full_name}** is doing:",
        f"• Revenue: **{_inr(stats.total_revenue)}** from {stats.total_units_sold} unit(s) sold",
        f"• Waiting to ship/deliver: **{stats.pending_items}** item(s)",
        f"• Live products: {stats.active_products} of {stats.total_products}",
        f"• Low stock: {stats.low_stock_products} product(s)",
        f"• Pending returns: {stats.pending_returns}",
        f"• Wallet balance: {_inr(stats.wallet_balance)}",
    ]
    return Reply("seller_stats", "\n".join(lines), actions=[("Dashboard", "/seller"), ("Orders", "/seller/orders")])


def _search_link(q: SearchQuery, fallback: bool) -> str:
    params: dict[str, str] = {}
    if len(q.stems) == 1 and not fallback:
        params["q"] = q.stems[0]
    if q.category and (q.category_strong or fallback or not q.stems):
        params["category"] = q.category.value
    for key, value in (("min_price", q.min_price), ("max_price", q.max_price)):
        if value is not None:
            params[key] = _plain(value)
    if q.sort and q.sort != "newest":  # newest is the shop's default order
        params["sort"] = q.sort
    if q.in_stock:
        params["in_stock"] = "true"
    return "/?" + urlencode(params) if params else "/"


def _search(db: Session, user: User | None, text: str, *, force: bool = False, add_hint: bool = False) -> Reply | None:
    q = parse_search(text)
    if not q.has_signal:
        # e.g. "show me something" – nothing to filter on, so suggest what's popular.
        return _trending(db) if force else None
    products, total, fallback = search_products(db, q)

    label = " ".join(q.raw_keywords) if q.raw_keywords else (q.category.value if q.category else "")
    for_label = f" for **{label}**" if label else ""
    price = ""
    if q.min_price is not None and q.max_price is not None:
        price = f" between {_inr(q.min_price)} and {_inr(q.max_price)}"
    elif q.max_price is not None:
        price = f" under {_inr(q.max_price)}"
    elif q.min_price is not None:
        price = f" above {_inr(q.min_price)}"

    if not products:
        return Reply(
            "product_search",
            f"Sorry, I couldn't find any products{for_label}{price}. Try a different keyword or a wider price range.",
            actions=[("Browse all products", "/")],
            suggestions=["Trending products", "Show categories", "Today's offers"],
        )

    sort = f" ({SORT_LABELS[q.sort]})" if q.sort else ""
    if fallback:
        text_out = (
            f"I couldn't find an exact match for **{label}**, but here are some picks from **{q.category.value}**{price}{sort}:"
        )
    elif total <= len(products):
        text_out = f"I found {total} product{'s' if total != 1 else ''}{for_label}{price}{sort}:"
    else:
        text_out = f"I found {total} products{for_label}{price}. Here are the top {len(products)}{sort}:"
    if user is None:
        text_out += "\nLog in to add items to your cart."
    elif user.role == UserRole.CUSTOMER and add_hint:
        text_out += "\nTap **Add to cart** on the one you want."
    actions = [("See all results", _search_link(q, fallback))] if total > len(products) or fallback else []
    if user is None:
        actions.append(("Log in", "/login"))
    return Reply("product_search", text_out, products=products, actions=actions, weak=fallback)


def _trending(db: Session) -> Reply:
    products = trending_products(db)
    if not products:
        return Reply("trending", "The store doesn't have any products in stock right now.")
    return Reply("trending", "Here's what's popular on ShopKart right now:", products=products,
                 actions=[("Browse all", "/?sort=rating")])


def _fallback(user: User | None) -> Reply:
    return Reply(
        "fallback",
        "Sorry, I didn't quite get that. I can search products (\"yoga mat under 1000\"), track orders, check your "
        "wallet or cart, share offers, and answer questions about payments, delivery and returns. Try one of these:",
    )


def _order_id(text: str) -> int | None:
    for pattern in ORDER_ID:
        if match := pattern.search(text):
            return int(match.group(1))
    return None


def route(db: Session, user: User | None, message: str) -> Reply:
    text = _normalize(message)
    words = set(_tokens(text))
    if not words:
        return _help(user)
    role = user.role if user else None

    if words <= GREETING_WORDS:
        return _greet(user)
    if BYE.search(text) and len(words) <= 5:
        return Reply("goodbye", "Bye for now! Happy shopping – I'm here whenever you need me.", suggestions=[])
    if words <= THANKS_WORDS or (THANKS.search(text) and len(words) <= 8):
        return Reply("thanks", "You're welcome! Is there anything else I can help you with?")

    order_id = _order_id(text)
    if ADD_TO_CART.search(text) and (reply := _search(db, user, text, add_hint=True)):
        return reply
    if CANCEL.search(text):
        return _cancel(db, user, order_id)
    if RETURNS.search(text):
        return _returns(db, user)
    if order_id is not None or ORDER_STRONG.search(text):
        return _orders(db, user, order_id)
    if role == UserRole.SELLER and SELLER_STATS.search(text):
        return _seller_summary(db, user, text)
    if HOW_TO_ORDER.search(text):
        return _how_to_order(user)
    if PAYMENTS.search(text):
        return _payments()
    if WALLET.search(text):
        return _wallet(db, user)
    if WISHLIST.search(text):
        return _wishlist(db, user)
    if CART.search(text):
        return _cart(db, user)
    if COUPONS.search(text):
        return _coupons(db, user)
    if SHIPPING.search(text):
        return _shipping()
    if ORDER_WEAK.search(text):
        # "I want to order a yoga mat" is a product search, "order help" is about orders.
        return _search(db, user, text) or _orders(db, user, None)
    if ACCOUNT.search(text):
        return _account(user, text)
    if SELL.search(text):
        return _sell(user)
    if CONTACT.search(text):
        return _contact(user)

    query = parse_search(text)
    if HELP.search(text) and not query.groups:
        return _help(user)
    if CATEGORIES.search(text) and not query.category:
        return _categories(db)
    if TRENDING.search(text) and not query.groups and not query.category:
        return _trending(db)
    if words & GREETING_WORDS and not query.has_signal:
        return _greet(user)
    return _search(db, user, text, force=bool(SEARCH_VERBS.search(text))) or _fallback(user)


def _to_response(user: User | None, reply: Reply) -> ChatResponse:
    return ChatResponse(
        intent=reply.intent,
        reply=reply.text,
        products=[ProductOut.model_validate(p) for p in reply.products],
        orders=[_order_card(o) for o in reply.orders],
        actions=[ChatAction(label=label, to=to) for label, to in reply.actions],
        suggestions=reply.suggestions if reply.suggestions is not None else default_suggestions(user),
    )


FOLLOW_UP = _rx(r"\b(it|this|that|these|those|them|they|one|ones|same|cheaper|similar|another|other|which|compare|better)\b")
AI_INTENTS = {"fallback", "product_search", "trending"}


def _wants_ai(reply: Reply, message: str, history) -> bool:
    """Clear-cut answers stay rule-based (instant, free); vague or conversational ones go to the AI."""
    if reply.intent == "fallback":
        return True
    if reply.intent == "product_search" and (not reply.products or reply.weak):
        return True
    return bool(history) and reply.intent in AI_INTENTS and bool(FOLLOW_UP.search(_normalize(message)))


def answer(db: Session, user: User | None, message: str, history=()) -> ChatResponse:
    reply = route(db, user, message)
    if _wants_ai(reply, message, history):
        from . import gemini  # local import: gemini uses this module's handlers as its tools

        if gemini.enabled():
            reply = gemini.ask(db, user, message, history) or reply
    return _to_response(user, reply)


def welcome(user: User | None) -> ChatResponse:
    return _to_response(user, _greet(user))
