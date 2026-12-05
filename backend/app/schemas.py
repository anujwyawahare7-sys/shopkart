from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    PlainSerializer,
    field_validator,
    model_validator,
)

from .models import (
    Category,
    DiscountType,
    ItemStatus,
    NotificationType,
    OrderStatus,
    PaymentMethod,
    PaymentStatus,
    ReturnStatus,
    TransactionType,
    UserRole,
)
from .payments import BANKS, luhn_valid

T = TypeVar("T")


def _ensure_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


Money = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
UTCDateTime = Annotated[datetime, AfterValidator(_ensure_utc)]
PositiveMoney = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
IndianPhone = Annotated[str, Field(pattern=r"^[6-9]\d{9}$", description="10 digit Indian mobile")]
Pincode = Annotated[str, Field(pattern=r"^\d{6}$")]
Password = Annotated[str, Field(min_length=8, max_length=72)]


def _strip(value):
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


Clean = BeforeValidator(_strip)


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


# ---------- Auth / Users ----------


class UserCreate(BaseModel):
    email: EmailStr
    password: Password
    full_name: Annotated[str, Clean] = Field(min_length=2, max_length=120)
    role: UserRole
    phone: Annotated[IndianPhone | None, Clean] = None
    store_name: Annotated[str | None, Clean] = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def _seller_needs_store(self) -> "UserCreate":
        if self.role == UserRole.ADMIN:
            raise ValueError("Admin accounts cannot be created through signup")
        if self.role == UserRole.SELLER and not self.store_name:
            raise ValueError("store_name is required for seller accounts")
        if self.role == UserRole.CUSTOMER:
            self.store_name = None
        return self


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)
    role: UserRole | None = None


class UserOut(ORMModel):
    id: int
    email: EmailStr
    full_name: str
    phone: str | None
    role: UserRole
    store_name: str | None
    address_line: str | None
    city: str | None
    state: str | None
    pincode: str | None
    wallet_balance: Money
    created_at: UTCDateTime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserUpdate(BaseModel):
    full_name: Annotated[str | None, Clean] = Field(default=None, min_length=2, max_length=120)
    phone: Annotated[IndianPhone | None, Clean] = None
    store_name: Annotated[str | None, Clean] = Field(default=None, max_length=120)
    address_line: Annotated[str | None, Clean] = Field(default=None, max_length=255)
    city: Annotated[str | None, Clean] = Field(default=None, max_length=80)
    state: Annotated[str | None, Clean] = Field(default=None, max_length=80)
    pincode: Annotated[Pincode | None, Clean] = None


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: Password


class MessageResponse(BaseModel):
    message: str


# ---------- Products ----------


def _validate_image_url(value: str | None) -> str | None:
    if value is None:
        return None
    if not value.startswith(("https://", "http://", "/uploads/")):
        raise ValueError("image_url must be an http(s) URL or an uploaded image path")
    if any(c in value for c in "\"'<> "):
        raise ValueError("image_url contains invalid characters")
    return value


ImageUrl = Annotated[
    Annotated[str, Field(max_length=500)] | None, Clean, AfterValidator(_validate_image_url)
]


class ProductCreate(BaseModel):
    name: Annotated[str, Clean] = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=5000)
    category: Category
    price: PositiveMoney
    stock: int = Field(ge=0, le=100_000)
    image_url: ImageUrl = None


class ProductUpdate(BaseModel):
    name: Annotated[str | None, Clean] = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    category: Category | None = None
    price: PositiveMoney | None = None
    stock: int | None = Field(default=None, ge=0, le=100_000)
    image_url: ImageUrl = None
    is_active: bool | None = None


class ProductOut(ORMModel):
    id: int
    seller_id: int
    seller_name: str
    name: str
    description: str
    category: str
    price: Money
    stock: int
    image_url: str | None
    is_active: bool
    is_blocked: bool
    rating_avg: Money
    rating_count: int
    created_at: UTCDateTime
    updated_at: UTCDateTime


class ProductPage(BaseModel):
    items: list[ProductOut]
    total: int
    page: int
    page_size: int
    pages: int


class UploadResponse(BaseModel):
    url: str


# ---------- Cart ----------


class CartItemAdd(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=100)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1, le=100)


class CartItemOut(ORMModel):
    id: int
    quantity: int
    product: ProductOut
    subtotal: Money


class CartOut(BaseModel):
    items: list[CartItemOut]
    total: Money
    item_count: int


# ---------- Payments ----------


class WalletPayment(BaseModel):
    method: Literal["wallet"]


class CodPayment(BaseModel):
    method: Literal["cod"]


class UpiPayment(BaseModel):
    method: Literal["upi"]
    upi_id: Annotated[str, Clean] = Field(
        pattern=r"^[a-zA-Z0-9.\-_]{2,64}@[a-zA-Z][a-zA-Z0-9]{1,31}$",
        description="Virtual payment address, e.g. name@okaxis",
    )


class CardPayment(BaseModel):
    method: Literal["card"]
    card_number: str = Field(repr=False)
    expiry: str = Field(description="MM/YY")
    cvv: str = Field(pattern=r"^\d{3,4}$", repr=False)
    name_on_card: Annotated[str, Clean] = Field(min_length=2, max_length=60)

    @field_validator("card_number", mode="before")
    @classmethod
    def _card_number(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("Invalid card number")
        digits = value.replace(" ", "").replace("-", "")
        if not digits.isdigit() or not 12 <= len(digits) <= 19 or not luhn_valid(digits):
            raise ValueError("Invalid card number")
        return digits

    @field_validator("expiry")
    @classmethod
    def _expiry(cls, value: str) -> str:
        value = value.strip()
        try:
            month_s, year_s = value.split("/")
            month, year = int(month_s), 2000 + int(year_s)
        except ValueError:
            raise ValueError("Expiry must be in MM/YY format") from None
        if len(year_s) != 2 or not 1 <= month <= 12:
            raise ValueError("Expiry must be in MM/YY format")
        now = datetime.now(timezone.utc)
        if (year, month) < (now.year, now.month):
            raise ValueError("Card has expired")
        return f"{month:02d}/{year_s}"


class NetBankingPayment(BaseModel):
    method: Literal["netbanking"]
    bank: str

    @field_validator("bank")
    @classmethod
    def _bank(cls, value: str) -> str:
        if value not in BANKS:
            raise ValueError("Unsupported bank")
        return value


OnlinePayment = Annotated[UpiPayment | CardPayment | NetBankingPayment, Field(discriminator="method")]
CheckoutPayment = Annotated[
    WalletPayment | CodPayment | UpiPayment | CardPayment | NetBankingPayment,
    Field(discriminator="method"),
]


# ---------- Orders ----------


class CheckoutRequest(BaseModel):
    shipping_name: Annotated[str, Clean] = Field(min_length=2, max_length=120)
    shipping_phone: Annotated[IndianPhone, Clean]
    shipping_address: Annotated[str, Clean] = Field(min_length=10, max_length=500)
    payment: CheckoutPayment = Field(default_factory=lambda: WalletPayment(method="wallet"))
    coupon_code: Annotated[str | None, Clean] = Field(default=None, max_length=30)


RETURN_REASONS = ("damaged", "wrong_item", "not_as_described", "quality", "no_longer_needed", "other")


class ReturnRequestCreate(BaseModel):
    reason: Literal[RETURN_REASONS]  # type: ignore[valid-type]
    comment: Annotated[str | None, Clean] = Field(default=None, max_length=500)


class ReturnInfo(ORMModel):
    id: int
    reason: str
    comment: str
    status: ReturnStatus
    seller_note: str | None
    refund_amount: Money
    created_at: UTCDateTime
    resolved_at: UTCDateTime | None


class OrderItemOut(ORMModel):
    id: int
    product_id: int | None
    seller_id: int
    seller_name: str
    product_name: str
    product_image_url: str | None
    unit_price: Money
    quantity: int
    subtotal: Money
    discount: Money
    status: ItemStatus
    delivered_at: UTCDateTime | None
    return_window_ends: UTCDateTime | None
    return_request: ReturnInfo | None


class OrderEventOut(ORMModel):
    id: int
    order_item_id: int | None
    status: str
    message: str
    created_at: UTCDateTime


class OrderOut(ORMModel):
    id: int
    status: OrderStatus
    total_amount: Money
    subtotal_amount: Money
    discount_amount: Money
    coupon_code: str | None
    refunded_amount: Money
    shipping_name: str
    shipping_phone: str
    shipping_address: str
    payment_method: PaymentMethod
    payment_status: PaymentStatus
    payment_summary: str | None
    payment_reference: str | None
    created_at: UTCDateTime
    updated_at: UTCDateTime
    items: list[OrderItemOut]
    events: list[OrderEventOut]


class AdminOrderOut(OrderOut):
    buyer_id: int
    buyer_name: str
    buyer_email: str


class SellerOrderItemOut(OrderItemOut):
    order_id: int
    buyer_name: str
    shipping_name: str
    shipping_phone: str
    shipping_address: str
    payment_method: PaymentMethod
    ordered_at: UTCDateTime


class ItemStatusUpdate(BaseModel):
    status: ItemStatus

    @field_validator("status")
    @classmethod
    def _not_placed(cls, value: ItemStatus) -> ItemStatus:
        if value in (ItemStatus.PLACED, ItemStatus.RETURNED):
            raise ValueError("status must be shipped, delivered or cancelled")
        return value


class SellerReturnOut(ORMModel):
    id: int
    order_id: int
    order_item_id: int
    buyer_name: str
    reason: str
    comment: str
    status: ReturnStatus
    seller_note: str | None
    refund_amount: Money
    created_at: UTCDateTime
    resolved_at: UTCDateTime | None
    item: OrderItemOut


class ReturnReject(BaseModel):
    note: Annotated[str, Clean] = Field(min_length=3, max_length=300)


class DailyPoint(BaseModel):
    date: date
    revenue: Money
    units: int
    orders: int


class TopProduct(BaseModel):
    product_id: int | None
    name: str
    units: int
    revenue: Money


class LowStockProduct(BaseModel):
    id: int
    name: str
    stock: int


class SellerAnalytics(BaseModel):
    days: int
    revenue: Money
    units: int
    orders: int
    daily: list[DailyPoint]
    top_products: list[TopProduct]
    low_stock: list[LowStockProduct]
    pending_returns: int
    average_rating: float | None
    review_count: int


class SellerStats(BaseModel):
    total_products: int
    active_products: int
    low_stock_products: int
    total_units_sold: int
    total_revenue: Money
    pending_items: int
    wallet_balance: Money
    pending_returns: int = 0


# ---------- Reviews ----------


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    title: Annotated[str | None, Clean] = Field(default=None, max_length=120)
    comment: Annotated[str | None, Clean] = Field(default=None, max_length=2000)


class ReviewOut(ORMModel):
    id: int
    product_id: int
    user_id: int
    reviewer_name: str
    rating: int
    title: str | None
    comment: str
    created_at: UTCDateTime
    updated_at: UTCDateTime


class ReviewPage(BaseModel):
    items: list[ReviewOut]
    total: int
    page: int
    pages: int
    average: float
    count: int
    distribution: dict[int, int]


class ReviewEligibility(BaseModel):
    can_review: bool
    review: ReviewOut | None


# ---------- Wishlist ----------


class WishlistAdd(BaseModel):
    product_id: int = Field(gt=0)


class WishlistItemOut(ORMModel):
    id: int
    product: ProductOut
    created_at: UTCDateTime


# ---------- Addresses ----------


class AddressIn(BaseModel):
    label: Annotated[str, Clean] = Field(default="Home", min_length=1, max_length=30)
    full_name: Annotated[str, Clean] = Field(min_length=2, max_length=120)
    phone: Annotated[IndianPhone, Clean]
    address_line: Annotated[str, Clean] = Field(min_length=5, max_length=255)
    city: Annotated[str, Clean] = Field(min_length=2, max_length=80)
    state: Annotated[str, Clean] = Field(min_length=2, max_length=80)
    pincode: Annotated[Pincode, Clean]
    is_default: bool = False


class AddressOut(ORMModel):
    id: int
    label: str
    full_name: str
    phone: str
    address_line: str
    city: str
    state: str
    pincode: str
    is_default: bool


# ---------- Coupons ----------


class CouponCreate(BaseModel):
    code: Annotated[str, Clean] = Field(pattern=r"^[A-Za-z0-9]{3,20}$")
    description: Annotated[str | None, Clean] = Field(default=None, max_length=200)
    discount_type: DiscountType
    value: PositiveMoney
    max_discount: PositiveMoney | None = None
    min_order_amount: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12, decimal_places=2)
    expires_on: date | None = None
    usage_limit: int | None = Field(default=None, ge=1, le=1_000_000)
    per_user_limit: int = Field(default=1, ge=1, le=100)

    @field_validator("code")
    @classmethod
    def _upper(cls, value: str) -> str:
        return value.upper()

    @model_validator(mode="after")
    def _check(self) -> "CouponCreate":
        if self.discount_type == DiscountType.PERCENT and self.value > 90:
            raise ValueError("Percentage discount cannot exceed 90%")
        if self.discount_type == DiscountType.FLAT:
            self.max_discount = None
        if self.expires_on is not None and self.expires_on < datetime.now(timezone.utc).date():
            raise ValueError("Expiry date cannot be in the past")
        return self


class CouponUpdate(BaseModel):
    is_active: bool


class CouponOut(ORMModel):
    id: int
    code: str
    description: str
    discount_type: DiscountType
    value: Money
    max_discount: Money | None
    min_order_amount: Money
    expires_at: UTCDateTime | None


class AdminCouponOut(CouponOut):
    usage_limit: int | None
    per_user_limit: int
    used_count: int
    is_active: bool
    created_at: UTCDateTime


class CouponApply(BaseModel):
    code: Annotated[str, Clean] = Field(min_length=1, max_length=30)


class CouponQuote(BaseModel):
    code: str
    description: str
    subtotal: Money
    discount: Money
    total: Money


# ---------- Wallet ----------


class TopUpRequest(BaseModel):
    amount: PositiveMoney
    payment: OnlinePayment


class WalletTransactionOut(ORMModel):
    id: int
    type: TransactionType
    amount: Money
    balance_after: Money
    description: str
    reference: str | None
    created_at: UTCDateTime


class WalletOut(BaseModel):
    balance: Money
    transactions: list[WalletTransactionOut]


# ---------- Notifications ----------


class NotificationOut(ORMModel):
    id: int
    type: NotificationType
    title: str
    message: str
    link: str | None
    is_read: bool
    created_at: UTCDateTime


class UnreadCount(BaseModel):
    count: int


# ---------- Admin ----------


class AdminUserOut(UserOut):
    is_active: bool


class AdminUserUpdate(BaseModel):
    is_active: bool


class WalletAdjustment(BaseModel):
    type: TransactionType
    amount: PositiveMoney
    reason: Annotated[str, Clean] = Field(min_length=3, max_length=200)


class AdminProductUpdate(BaseModel):
    is_blocked: bool
    reason: Annotated[str | None, Clean] = Field(default=None, max_length=200)


class PaymentMethodStat(BaseModel):
    method: PaymentMethod
    orders: int
    amount: Money


class AdminStats(BaseModel):
    total_customers: int
    total_sellers: int
    inactive_users: int
    total_products: int
    live_products: int
    blocked_products: int
    out_of_stock_products: int
    total_orders: int
    orders_by_status: dict[str, int]
    gross_sales: Money
    total_refunded: Money
    total_discounts: Money = Decimal("0")
    cod_pending_amount: Money
    payments_by_method: list[PaymentMethodStat]
    recent_orders: list[AdminOrderOut]


class Broadcast(BaseModel):
    audience: Literal["all", "customers", "sellers"] = "all"
    title: Annotated[str, Clean] = Field(min_length=3, max_length=150)
    message: Annotated[str, Clean] = Field(min_length=3, max_length=500)


# ---------- Shopping assistant (chatbot) ----------


class ChatTurn(BaseModel):
    role: Literal["user", "bot"]
    text: str = Field(max_length=2000)


class ChatRequest(BaseModel):
    message: Annotated[str, Clean] = Field(min_length=1, max_length=500)
    # Recent conversation (oldest first) so the AI assistant can follow up on earlier messages.
    history: list[ChatTurn] = Field(default_factory=list, max_length=10)


class ChatAction(BaseModel):
    label: str
    # Always an in-app path (starts with "/"), never an external URL.
    to: str


class ChatOrder(BaseModel):
    id: int
    status: OrderStatus
    payment_status: PaymentStatus
    total_amount: Money
    item_count: int
    headline: str
    latest_update: str | None
    created_at: UTCDateTime


class ChatResponse(BaseModel):
    intent: str
    reply: str
    products: list[ProductOut] = []
    orders: list[ChatOrder] = []
    actions: list[ChatAction] = []
    suggestions: list[str] = []
