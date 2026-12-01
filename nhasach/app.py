# ==============================================================================
# PHẦN 1: NHẬP THƯ VIỆN & KHỞI TẠO ỨNG DỤNG
# ==============================================================================

# Nhập các công cụ cốt lõi của Flask:
# - Flask: tạo đối tượng ứng dụng web
# - render_template: đọc file HTML trong thư mục templates/ và điền dữ liệu vào
# - request: lấy dữ liệu người dùng gửi lên (qua URL ?q=... hoặc qua Form POST)
# - session: bộ nhớ tạm lưu trữ trên trình duyệt (dùng để lưu giỏ hàng)
# - redirect, url_for: chuyển hướng trình duyệt sang một route khác
# - flash: gửi thông báo nhanh một lần (xanh/đỏ/vàng) sang trang tiếp theo
import os
import uuid
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, session, redirect, url_for, flash

# Nhập công cụ bảo vệ form chống tấn công giả mạo yêu cầu (CSRF)
from flask_wtf.csrf import CSRFProtect

# Nhập các hàm hỗ trợ truy vấn SQLAlchemy 2.0:
# - func: gọi các hàm tổng hợp của SQL như COUNT(), SUM(), AVG()
# - or_: kết hợp nhiều điều kiện tìm kiếm bằng phép toán HOẶC
from sqlalchemy import func, or_


# Nhập đối tượng db, các bảng dữ liệu và hàm tính phí ship từ models.py
from models import db, Category, Book, Order, OrderItem, OrderHistory, shipping_fee, PAYMENT_LABELS
from forms import CheckoutForm, BookForm
from models import db, Category, Book, Order, OrderItem
# Khởi tạo ứng dụng Flask; __name__ giúp Flask biết thư mục gốc hiện tại để tìm templates/ và static/
app = Flask(__name__)

# Khóa bí mật dùng để ký mã hóa cookie của Session và sinh chuỗi token chống CSRF
app.config["SECRET_KEY"] = "dev-chi-dung-khi-phat-trien"

# Cấu hình đường dẫn kết nối CSDL SQLite (tự động tạo file nhasach.db trong thư mục instance/)
if os.environ.get("VERCEL"):
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:////tmp/nhasach.db" # giúp để phân biệt server trên máy cá nhân hay trên vercel
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///nhasach.db"

# Gắn đối tượng SQLAlchemy (db) vào ứng dụng Flask hiện tại
db.init_app(app)

# Kích hoạt lá chắn CSRF: mọi form gửi bằng phương thức POST bắt buộc phải có csrf_token hợp lệ
csrf = CSRFProtect(app)

# Khai báo header trả về dạng văn bản thuần tiếng Việt (dùng cho route kiểm thử /them-mau)
TEXT = {"Content-Type": "text/plain; charset=utf-8"}

# Mở ngữ cảnh ứng dụng (app_context) để SQLAlchemy biết đang làm việc với app nào,
# sau đó quét toàn bộ các class kế thừa db.Model trong models.py và tạo bảng trong SQLite nếu chưa có
with app.app_context():
    db.create_all()


# ==============================================================================
# PHẦN 2: TIỆN ÍCH TOÀN CỤC & DỮ LIỆU MẪU
# ==============================================================================

# @app.context_processor biến hàm này thành "bộ tiêm biến tự động":
# Bất kỳ file HTML nào được render cũng tự động nhận được biến cart_total_qty
# (dùng để hiển thị con số màu cam trên thanh menu ở mọi trang)
@app.context_processor
def inject_cart_count():
    # Lấy từ điển giỏ hàng từ session; nếu khách chưa thêm gì thì mặc định là từ điển rỗng {}
    cart = session.get("cart", {})
    # Tính tổng tất cả số lượng sách đang có trong giỏ (VD: {"1": 2, "3": 1} -> 2 + 1 = 3)
    return dict(cart_total_qty=sum(cart.values()))


# Route chỉ nhận phương thức GET để nạp nhanh dữ liệu mẫu vào CSDL
@app.get("/them-mau")
def add_sample():
    # Đếm tổng số dòng hiện có trong bảng Book bằng cú pháp SQLAlchemy 2.0
    total = db.session.scalar(db.select(func.count(Book.id)))
    # Nếu trong bảng đã có sách rồi (> 0) thì dừng lại ngay, tránh nạp trùng lặp gây lỗi Unique
    if total > 0:
        return f"Đã có {total} cuốn sách, không thêm nữa.", TEXT

    # Tạo 6 đối tượng danh mục trong bộ nhớ Python (chưa ghi xuống file nhasach.db)
    cat_laptrinh = Category(name="Lập trình", description="Sách ngôn ngữ lập trình và phát triển web")
    cat_csdl = Category(name="Cơ sở dữ liệu", description="Thiết kế CSDL và ngôn ngữ SQL")
    cat_congcu = Category(name="Công cụ", description="Quản lý mã nguồn Git và công cụ lập trình")
    cat_mang = Category(name="Mạng", description="Kiến trúc và giao thức mạng máy tính")
    cat_kynang = Category(name="Kỹ năng lập trình", description="Tư duy thiết kế và viết mã sạch")
    cat_thietke = Category(name="Thiết kế", description="Thiết kế giao diện UI/UX")

    # Đưa cả 6 danh mục vào hàng chờ của phiên làm việc (session)
    db.session.add_all([cat_laptrinh, cat_csdl, cat_congcu, cat_mang, cat_kynang, cat_thietke])
    # Ghi thực sự xuống SQLite để database tự động cấp số ID (1, 2, 3...) cho từng danh mục
    db.session.commit()

    # Tạo 6 đối tượng sách và gắn khóa ngoại category_id bằng chính ID vừa sinh ra ở bước trên
    db.session.add_all([
        Book(title="Lập trình Python cơ bản", author="Nguyễn Văn A", publisher="NXB Đại học Huế", year=2024, price=95000, stock=30, description="Giáo trình nhập môn lập trình Python cơ bản.", category_id=cat_laptrinh.id),
        Book(title="Giáo trình Flask", author="Miguel Grinberg", publisher="NXB Khoa học", year=2023, price=120000, stock=20, description="Hướng dẫn xây dựng ứng dụng web với Python Flask.", category_id=cat_laptrinh.id),
        Book(title="Cơ sở dữ liệu", author="Trần Văn B", publisher="NXB Giáo dục", year=2022, price=85000, stock=0, description="Nguyên lý hệ quản trị cơ sở dữ liệu quan hệ.", category_id=cat_csdl.id),
        Book(title="Pro Git", author="Scott Chacon", publisher="Apress", year=2020, price=150000, stock=15, description="Tài liệu toàn tập về quản lý phiên bản với Git.", category_id=cat_congcu.id),
        Book(title="Mạng máy tính", author="Lê Văn C", publisher="NXB Bách Khoa", year=2021, price=110000, stock=12, description="Giáo trình mạng máy tính và truyền số liệu.", category_id=cat_mang.id),
        Book(title="Clean Code", author="Robert C. Martin", publisher="Prentice Hall", year=2008, price=180000, stock=5, description="Nghệ thuật viết mã nguồn sạch và dễ bảo trì.", category_id=cat_kynang.id),
    ])
    # Lưu toàn bộ 6 cuốn sách xuống file nhasach.db
    db.session.commit()
    return "Đã thêm 6 danh mục và 6 cuốn sách mẫu thành công!", TEXT


# ==============================================================================
# PHẦN 3: TRANG BÁN HÀNG - XEM SÁCH (MÀN HÌNH 1 & 2)
# ==============================================================================

# Gắn cả 2 đường dẫn "/" và "/books" vào cùng 1 hàm để mở trang chủ là thấy ngay danh sách sách
@app.get("/")
@app.get("/books")
def book_list():
    # Lấy từ khóa tìm kiếm ?q=... trên thanh địa chỉ; .strip() để cắt khoảng trắng thừa 2 đầu
    q = request.args.get("q", "").strip()
    # Lấy mã danh mục ?category_id=... và tự động ép kiểu sang số nguyên (int)
    category_id = request.args.get("category_id", type=int)

    # Khởi tạo câu truy vấn gốc: SELECT * FROM books (chưa chạy xuống DB ngay)
    stmt = db.select(Book)

    # Nếu người dùng có nhập từ khóa tìm kiếm -> nối thêm mệnh đề WHERE (tên chứa q HOẶC tác giả chứa q)
    # ilike() giúp tìm gần đúng không phân biệt chữ hoa hay chữ thường
    if q:
        stmt = stmt.where(or_(Book.title.ilike(f"%{q}%"), Book.author.ilike(f"%{q}%")))

    # Nếu người dùng có chọn lọc theo danh mục -> nối thêm điều kiện lọc đúng category_id đó
    if category_id:
        stmt = stmt.where(Book.category_id == category_id)

    # Thực thi câu lệnh SQL đã ghép ở trên và lấy về danh sách (list) các đối tượng Book
    books = db.session.execute(stmt).scalars().all()
    # Lấy toàn bộ danh mục để đổ vào ô chọn <select> trên thanh tìm kiếm
    categories = db.session.execute(db.select(Category)).scalars().all()

    # Gửi dữ liệu sang books.html; truyền kèm q và selected_cat để giữ nguyên lựa chọn trên form
    return render_template("books.html", books=books, categories=categories, q=q, selected_cat=category_id)


# Đường dẫn động <int:book_id>: tự động bắt số ID trên URL (VD: /books/2 -> book_id = 2)
@app.get("/books/<int:book_id>")
def book_detail(book_id):
    book = db.get_or_404(Book, book_id)
    # Số cuốn này đã có trong giỏ và số lượng tối đa còn có thể thêm
    in_cart = session.get("cart", {}).get(str(book_id), 0)
    max_can_add = max(0, book.stock - in_cart)
    return render_template("book_detail.html", book=book, in_cart=in_cart, max_can_add=max_can_add)


# ==============================================================================
# PHẦN 4: CHỨC NĂNG GIỎ HÀNG BẰNG SESSION (MÀN HÌNH 3)
# ==============================================================================

# 1. THÊM SÁCH VÀO GIỎ
# Chỉ nhận POST vì hành động này làm thay đổi trạng thái dữ liệu
@app.post("/cart/add/<int:book_id>")
def cart_add(book_id):
    # Kiểm tra sách có tồn tại trong DB không
    book = db.get_or_404(Book, book_id)
    # Lấy số lượng từ ô input name="quantity"; nếu bấm nút ở trang danh sách thì mặc định là 1
    qty = request.form.get("quantity", 1, type=int)

    # Đọc giỏ hàng hiện tại từ session
    cart = session.get("cart", {})
    # Ép book_id sang chuỗi (str) vì Session lưu dạng JSON chỉ chấp nhận key là chuỗi
    key = str(book_id)
    # Lấy số lượng cuốn sách này đã có sẵn trong giỏ (chưa có thì trả về 0)
    current_in_cart = cart.get(key, 0)
    # Tính số lượng tối đa còn có thể thêm được = Tồn kho thực tế - Số đã nằm trong giỏ
    max_can_add = book.stock - current_in_cart

    # Kiểm tra hợp lệ ở phía server để chặn người dùng cố tình gửi số âm hoặc vượt tồn kho
    if qty < 1 or qty > max_can_add:
        flash(f"Số lượng không hợp lệ (chỉ có thể thêm tối đa {max_can_add} cuốn).", "danger")
    else:
        # Cộng dồn số lượng mới vào số lượng cũ trong giỏ
        cart[key] = current_in_cart + qty
        # Gán ngược lại vào session["cart"] để Flask lưu thay đổi vào cookie
        session["cart"] = cart
        flash(f"✓ Đã thêm {qty} × {book.title} vào giỏ hàng.", "success")

    # Mẫu PRG (Post-Redirect-Get): Chuyển hướng về lại đúng trang người dùng vừa đứng
    return redirect(request.referrer or url_for("book_list"))


# 2. XEM GIỎ HÀNG
@app.get("/cart")
def view_cart():
    # Lấy từ điển giỏ hàng từ session, ví dụ: {"1": 2, "4": 1}
    cart = session.get("cart", {})
    items = []         # Danh sách chứa thông tin chi tiết từng dòng sách để vẽ bảng
    total_amount = 0   # Biến cộng dồn tổng tiền cả giỏ

    # Duyệt qua từng cặp (mã sách dạng chuỗi, số lượng mua) trong giỏ
    for book_id_str, qty in cart.items():
        # Truy vấn thông tin và giá mới nhất từ SQLite (không lưu giá trong session)
        book = db.session.get(Book, int(book_id_str))
        if book:
            subtotal = book.price * qty   # Thành tiền của dòng sách này
            total_amount += subtotal      # Cộng dồn vào tổng tiền cả giỏ
            items.append({
                "book": book,
                "qty": qty,
                "subtotal": subtotal
            })

    # Render giao diện cart.html kèm danh sách các món hàng và tổng tiền
    return render_template("cart.html", items=items, total_amount=total_amount)


# 3. CẬP NHẬT SỐ LƯỢNG (+1 / -1) & XÓA 1 ĐẦU SÁCH
@app.post("/cart/update/<int:book_id>")
def cart_update(book_id):
    # Đọc giá trị của nút bấm được gửi lên ('inc' = tăng, 'dec' = giảm, 'remove' = xóa)
    action = request.form.get("action")
    cart = session.get("cart", {})
    key = str(book_id)

    # Chỉ xử lý nếu mã sách này đang có mặt trong giỏ
    if key in cart:
        book = db.session.get(Book, book_id)
        # Nếu bấm '+' và số lượng trong giỏ vẫn nhỏ hơn tồn kho -> tăng thêm 1
        if action == "inc" and book and cart[key] < book.stock:
            cart[key] += 1
        # Nếu bấm '-' -> giảm đi 1; nếu giảm về 0 thì xóa luôn đầu sách đó khỏi giỏ
        elif action == "dec":
            cart[key] -= 1
            if cart[key] <= 0:
                del cart[key]
        # Nếu bấm '✕ Xoá' -> xóa thẳng đầu sách đó khỏi từ điển cart
        elif action == "remove":
            del cart[key]
            flash("Đã xoá sách khỏi giỏ hàng.", "info")

        # Lưu giỏ hàng đã cập nhật trở lại session
        session["cart"] = cart

    # Chuyển hướng về trang giỏ hàng (PRG)
    return redirect(url_for("view_cart"))


# 4. XÓA TOÀN BỘ GIỎ HÀNG
@app.post("/cart/clear")
def cart_clear():
    # Xóa sạch khóa "cart" khỏi session (dùng None để không báo lỗi nếu giỏ vốn đã rỗng)
    session.pop("cart", None)
    flash("Đã xoá toàn bộ giỏ hàng.", "info")
    return redirect(url_for("view_cart"))


# ==============================================================================
# PHẦN 5: ĐẶT HÀNG & XÁC NHẬN ĐƠN (MÀN HÌNH 4 & 5)
# ==============================================================================

# Hàm phụ trợ tính tạm tính, phí giao hàng và tổng cộng từ session["cart"]
def _build_cart_summary():
    cart = session.get("cart", {})
    items = []
    subtotal = 0
    for book_id_str, qty in cart.items():
        book = db.session.get(Book, int(book_id_str))
        if book:
            line_total = book.price * qty
            subtotal += line_total
            items.append({"book": book, "qty": qty, "subtotal": line_total})
    fee = shipping_fee(subtotal)  # 0đ nếu tạm tính từ 200.000đ trở lên, ngược lại 20.000đ
    return items, subtotal, fee, subtotal + fee


# MÀN HÌNH 4: Nhập thông tin giao hàng & Chốt đơn
@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    items, subtotal, fee, grand_total = _build_cart_summary()

    # Chặn truy cập trực tiếp /checkout nếu giỏ hàng đang rỗng
    if not items:
        flash("Giỏ hàng của bạn đang trống, vui lòng chọn sách trước khi đặt hàng.", "warning")
        return redirect(url_for("view_cart"))

    form = CheckoutForm()

    # Kiểm tra phương thức POST + CSRF token + toàn bộ quy tắc nhập liệu trong CheckoutForm
    if form.validate_on_submit():
        # Bước 1: Kiểm tra lại tồn kho thực tế trong CSDL ngay lúc bấm đặt hàng
        for item in items:
            db.session.refresh(item["book"])
            if item["qty"] > item["book"].stock:
                flash(
                    f"Sách '{item['book'].title}' chỉ còn {item['book'].stock} cuốn trong kho, không đủ số lượng bạn đặt ({item['qty']}).",
                    "danger"
                )
                return redirect(url_for("view_cart"))

        # Bước 2: Tạo bản ghi đơn hàng mới (bảng orders)
        order = Order(
            customer_name=form.customer_name.data.strip(),
            phone=form.phone.data.strip(),
            email=form.email.data.strip() if form.email.data else None,
            address=form.address.data.strip(),
            note=form.note.data.strip() if form.note.data else None,
            payment_method=form.payment_method.data,
            shipping_fee=fee,
            total_amount=grand_total
        )
        db.session.add(order)
        db.session.flush()  # Xin cấp sẵn order.id từ SQLite trước khi lưu chi tiết đơn

        # Bước 3: Lưu từng đầu sách vào bảng order_items và trừ tồn kho tương ứng
        for item in items:
            db.session.add(OrderItem(
                order_id=order.id,
                book_id=item["book"].id,
                quantity=item["qty"],
                unit_price=item["book"].price
            ))
            item["book"].stock -= item["qty"]

        # Bước 4: Ghi mốc lịch sử trạng thái đầu tiên vào bảng order_histories
        db.session.add(OrderHistory(order_id=order.id, status="Đặt hàng"))

        # Bước 5: Lưu trọn gói toàn bộ thay đổi xuống CSDL
        db.session.commit()

        # Bước 6: Xóa sạch giỏ hàng trong session và chuyển sang trang xác nhận (PRG)
        session.pop("cart", None)
        return redirect(url_for("order_success", order_id=order.id))

    return render_template(
        "checkout.html",
        form=form,
        items=items,
        subtotal=subtotal,
        fee=fee,
        grand_total=grand_total
    )


# MÀN HÌNH 5: Trang xác nhận đặt hàng thành công
@app.get("/orders/<int:order_id>")
def order_success(order_id):
    order = db.get_or_404(Order, order_id)
    return render_template("order_success.html", order=order, payment_labels=PAYMENT_LABELS)


# ==============================================================================
# PHẦN 6: KHU VỰC QUẢN TRỊ - QUẢN LÝ SÁCH (/admin/books)
# ==============================================================================

def _save_book_image(file_storage):
    """Lưu file ảnh upload vào thư mục static/uploads/ và trả về tên file duy nhất."""
    if not file_storage or not file_storage.filename:
        return None
    ext = os.path.splitext(secure_filename(file_storage.filename))[1].lower()
    filename = f"{uuid.uuid4().hex[:12]}{ext}"
    upload_dir = os.path.join(app.root_path, "static", "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    file_storage.save(os.path.join(upload_dir, filename))
    return filename


@app.get("/admin")
@app.get("/admin/books")
def admin_books():
    q = request.args.get("q", "").strip()
    stmt = db.select(Book).order_by(Book.id.desc())
    if q:
        stmt = stmt.where(or_(Book.title.ilike(f"%{q}%"), Book.author.ilike(f"%{q}%")))
    books = db.session.execute(stmt).scalars().all()
    return render_template("admin_books.html", books=books, q=q)


@app.route("/admin/books/create", methods=["GET", "POST"])
def admin_book_create():
    form = BookForm()
    categories = db.session.execute(db.select(Category)).scalars().all()
    form.category_id.choices = [(c.id, c.name) for c in categories]

    if form.validate_on_submit():
        filename = _save_book_image(form.image.data)
        book = Book(
            title=form.title.data.strip(),
            author=form.author.data.strip(),
            category_id=form.category_id.data,
            publisher=form.publisher.data.strip() if form.publisher.data else None,
            year=form.year.data,
            price=form.price.data,
            stock=form.stock.data,
            image=filename,
            description=form.description.data.strip() if form.description.data else None,
        )
        db.session.add(book)
        db.session.commit()
        flash(f"✓ Đã thêm sách mới: {book.title}", "success")
        return redirect(url_for("admin_books"))

    return render_template("admin_book_form.html", form=form, title="Thêm sách mới", book=None)


@app.route("/admin/books/<int:book_id>/edit", methods=["GET", "POST"])
def admin_book_edit(book_id):
    book = db.get_or_404(Book, book_id)
    form = BookForm(obj=book)
    categories = db.session.execute(db.select(Category)).scalars().all()
    form.category_id.choices = [(c.id, c.name) for c in categories]

    if form.validate_on_submit():
        book.title = form.title.data.strip()
        book.author = form.author.data.strip()
        book.category_id = form.category_id.data
        book.publisher = form.publisher.data.strip() if form.publisher.data else None
        book.year = form.year.data
        book.price = form.price.data
        book.stock = form.stock.data
        book.description = form.description.data.strip() if form.description.data else None

        new_filename = _save_book_image(form.image.data)
        if new_filename:
            book.image = new_filename

        db.session.commit()
        flash(f"✓ Đã cập nhật sách: {book.title}", "success")
        return redirect(url_for("admin_books"))

    return render_template("admin_book_form.html", form=form, title=f"Sửa sách #{book.id}", book=book)


@app.post("/admin/books/<int:book_id>/delete")
def admin_book_delete(book_id):
    book = db.get_or_404(Book, book_id)
    if book.order_items:
        flash("Không thể xoá sách này vì đã phát sinh trong đơn hàng của khách!", "danger")
    else:
        db.session.delete(book)
        db.session.commit()
        flash(f"Đã xoá sách: {book.title}", "info")
    return redirect(url_for("admin_books"))

# ==============================================================================
# PHẦN 7: QUẢN LÝ DANH MỤC (/admin/categories)
# ==============================================================================

@app.route("/admin/categories", methods=["GET", "POST"])
def admin_categories():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Tên danh mục không được để trống!", "danger")
        else:
            exists = db.session.scalar(db.select(Category).where(Category.name == name))
            if exists:
                flash(f"Danh mục '{name}' đã tồn tại!", "warning")
            else:
                db.session.add(Category(name=name))
                db.session.commit()
                flash(f"✓ Đã thêm danh mục: {name}", "success")
        return redirect(url_for("admin_categories"))

    categories = db.session.execute(db.select(Category).order_by(Category.id.asc())).scalars().all()
    return render_template("admin_categories.html", categories=categories)


@app.post("/admin/categories/<int:cat_id>/edit")
def admin_category_edit(cat_id):
    cat = db.get_or_404(Category, cat_id)
    new_name = request.form.get("name", "").strip()
    if not new_name:
        flash("Tên danh mục không được để trống!", "danger")
    else:
        cat.name = new_name
        db.session.commit()
        flash("✓ Đã cập nhật tên danh mục!", "success")
    return redirect(url_for("admin_categories"))


@app.post("/admin/categories/<int:cat_id>/delete")
def admin_category_delete(cat_id):
    cat = db.get_or_404(Category, cat_id)
    if cat.books:
        flash("Không thể xoá danh mục đang chứa sách!", "danger")
    else:
        db.session.delete(cat)
        db.session.commit()
        flash(f"Đã xoá danh mục: {cat.name}", "info")
    return redirect(url_for("admin_categories"))


# ==============================================================================
# PHẦN 8: QUẢN LÝ ĐƠN HÀNG (/admin/orders)
# ==============================================================================

ORDER_STATUSES = [
    ("pending", "Chờ xác nhận", "bg-warning text-dark"),
    ("confirmed", "Đã xác nhận", "bg-info text-dark"),
    ("shipping", "Đang giao hàng", "bg-primary"),
    ("completed", "Hoàn thành", "bg-success"),
    ("cancelled", "Đã huỷ", "bg-danger"),
]


@app.get("/admin/orders")
def admin_orders():
    status_filter = request.args.get("status", "").strip()
    stmt = db.select(Order).order_by(Order.id.desc())
    if status_filter:
        stmt = stmt.where(Order.status == status_filter)
    orders = db.session.execute(stmt).scalars().all()
    status_map = {code: (label, badge) for code, label, badge in ORDER_STATUSES}
    return render_template(
        "admin_orders.html",
        orders=orders,
        status_filter=status_filter,
        statuses=ORDER_STATUSES,
        status_map=status_map,
    )


@app.get("/admin/orders/<int:order_id>")
def admin_order_detail(order_id):
    order = db.get_or_404(Order, order_id)
    status_map = {code: (label, badge) for code, label, badge in ORDER_STATUSES}
    return render_template(
        "admin_order_detail.html",
        order=order,
        statuses=ORDER_STATUSES,
        status_map=status_map,
    )


@app.post("/admin/orders/<int:order_id>/status")
def admin_order_status(order_id):
    order = db.get_or_404(Order, order_id)
    new_status = request.form.get("status", "").strip()
    valid_codes = {code for code, _, _ in ORDER_STATUSES}

    if new_status not in valid_codes:
        flash("Trạng thái không hợp lệ!", "danger")
        return redirect(url_for("admin_order_detail", order_id=order.id))

    # Nếu chuyển sang 'cancelled' từ trạng thái chưa huỷ -> hoàn trả tồn kho
    if new_status == "cancelled" and order.status != "cancelled":
        for item in order.items:
            if item.book:
                item.book.stock += item.quantity

    order.status = new_status
    db.session.commit()
    flash(f"✓ Đã cập nhật trạng thái đơn hàng #{order.id}!", "success")
    return redirect(url_for("admin_order_detail", order_id=order.id))
# ==============================================================================
# PHẦN 5: KHỞI CHẠY SERVER PHÁT TRIỂN
# ==============================================================================

# Chỉ chạy server khi file app.py được thực thi trực tiếp (không chạy khi bị file khác import)
if __name__ == "__main__":
    # debug=True giúp tự động tải lại server mỗi khi bạn lưu code và hiện chi tiết lỗi trên web
    app.run(debug=True)