from datetime import datetime
from typing import Optional
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# 1. Tạo lớp nền tảng theo chuẩn SQLAlchemy 2.0
class Base(DeclarativeBase):
    pass

# Khởi tạo đối tượng db dùng chung cho toàn bộ ứng dụng
db = SQLAlchemy(model_class=Base)

# 2. Các hằng số nghiệp vụ dùng cho cả Phần A và Phần B
PENDING, SHIPPING, DONE, CANCELLED = "Chờ xác nhận", "Đang giao", "Hoàn tất", "Đã huỷ"
STATUSES = {
    PENDING: [SHIPPING, CANCELLED],   # Từ Chờ xác nhận chỉ được sang Đang giao hoặc Đã huỷ
    SHIPPING: [DONE, CANCELLED],     # Từ Đang giao chỉ được sang Hoàn tất hoặc Đã huỷ
    DONE: [],                        # Hoàn tất thì khóa lại, không đổi được nữa
    CANCELLED: [],                   # Đã huỷ thì khóa lại
}
PAYMENT_LABELS = {"cod": "Tiền mặt khi nhận hàng", "bank": "Chuyển khoản"}
SHIPPING_FEE = 20000
FREE_SHIP_FROM = 200000

def shipping_fee(subtotal: int) -> int:
    # Tạm tính >= 200.000đ thì miễn phí ship (0đ), ngược lại tính 20.000đ
    return 0 if subtotal >= FREE_SHIP_FROM else SHIPPING_FEE

# BẢNG 1: Danh mục sách (categories)
class Category(db.Model):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[Optional[str]] = mapped_column(String(255)) # Optional = cho phép để trống (NULL)

    # Quan hệ 1-nhiều: Một danh mục chứa danh sách (list) nhiều cuốn sách
    books: Mapped[list["Book"]] = relationship(back_populates="category")

    def __repr__(self):
        return f"<Category {self.name}>"

# BẢNG 2: Sách (books)
class Book(db.Model):
    __tablename__ = "books"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), unique=True)
    author: Mapped[str] = mapped_column(String(100))
    publisher: Mapped[Optional[str]] = mapped_column(String(100))
    year: Mapped[Optional[int]]
    price: Mapped[int]
    stock: Mapped[int] = mapped_column(default=0)
    description: Mapped[Optional[str]] = mapped_column(Text)
    image: Mapped[Optional[str]] = mapped_column(String(100))
    # Khóa ngoại trỏ tới tên bảng thật trong SQLite là "categories.id"
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))

    # Thuộc tính ảo trong Python giúp gọi trực tiếp book.category.name
    category: Mapped["Category"] = relationship(back_populates="books")
    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="book")

    def __repr__(self):
        return f"<Book {self.title} - {self.price}đ>"

# BẢNG 3: Đơn hàng (orders)
class Order(db.Model):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(15))
    email: Mapped[Optional[str]] = mapped_column(String(120))
    address: Mapped[str] = mapped_column(String(255))
    note: Mapped[Optional[str]] = mapped_column(Text)
    payment_method: Mapped[str] = mapped_column(String(20))
    shipping_fee: Mapped[int] = mapped_column(default=0)
    total_amount: Mapped[int]
    status: Mapped[str] = mapped_column(String(30), default=PENDING) # Lưu trạng thái hiện tại
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)

    items: Mapped[list["OrderItem"]] = relationship(back_populates="order")
    # Tự động sắp xếp lịch sử theo thời gian tăng dần
    histories: Mapped[list["OrderHistory"]] = relationship(
        back_populates="order", order_by="OrderHistory.created_at"
    )

    def __repr__(self):
        return f"<Order #{self.id} {self.customer_name}>"

# BẢNG 4: Chi tiết từng sách trong đơn hàng (order_items)
class OrderItem(db.Model):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"))
    quantity: Mapped[int]
    unit_price: Mapped[int] # Lưu giá tại lúc đặt, tránh bị sai lệch nếu sau này Admin đổi giá sách

    order: Mapped["Order"] = relationship(back_populates="items")
    book: Mapped["Book"] = relationship(back_populates="order_items")

# BẢNG 5: Lịch sử thay đổi trạng thái đơn hàng (order_histories)
class OrderHistory(db.Model):
    __tablename__ = "order_histories"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    status: Mapped[str] = mapped_column(String(50)) # VD: "Đặt hàng", "Đang giao", "Hoàn tất"
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)

    order: Mapped["Order"] = relationship(back_populates="histories")