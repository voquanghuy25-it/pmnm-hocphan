from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, TextAreaField, RadioField, IntegerField, SelectField, SubmitField
from wtforms.validators import DataRequired, Length, Optional, Email, Regexp, NumberRange

class CheckoutForm(FlaskForm):
    # Họ tên bắt buộc nhập
    customer_name = StringField(
        "Họ tên *",
        validators=[DataRequired(message="Vui lòng nhập họ tên."), Length(max=100)]
    )

    # Số điện thoại bắt buộc: đúng 10 chữ số, bắt đầu bằng số 0
    phone = StringField(
        "Số điện thoại *",
        validators=[
            DataRequired(message="Vui lòng nhập số điện thoại."),
            Regexp(r"^0\d{9}$", message="Số điện thoại gồm 10 chữ số và bắt đầu bằng số 0.")
        ]
    )

    # Email không bắt buộc, nhưng nếu nhập thì phải đúng định dạng
    email = StringField(
        "Email",
        validators=[Optional(), Email(message="Địa chỉ email không hợp lệ."), Length(max=120)]
    )

    # Địa chỉ giao hàng bắt buộc nhập
    address = StringField(
        "Địa chỉ giao hàng *",
        validators=[DataRequired(message="Vui lòng nhập địa chỉ giao hàng."), Length(max=255)]
    )

    # Ghi chú đơn hàng (tùy chọn)
    note = TextAreaField("Ghi chú", validators=[Optional()])

    # Phương thức thanh toán (mặc định là Tiền mặt khi nhận hàng)
    payment_method = RadioField(
        "Thanh toán *",
        choices=[
            ("cod", "Tiền mặt khi nhận hàng"),
            ("bank", "Chuyển khoản")
        ],
        default="cod",
        validators=[DataRequired()]
    )

    submit = SubmitField("Xác nhận đặt hàng")
    

class BookForm(FlaskForm):
    title = StringField("Tên sách", validators=[DataRequired(message="Vui lòng nhập tên sách"), Length(max=200)])
    author = StringField("Tác giả", validators=[DataRequired(message="Vui lòng nhập tên tác giả"), Length(max=150)])
    category_id = SelectField("Danh mục", coerce=int, validators=[DataRequired()])
    publisher = StringField("Nhà xuất bản", validators=[Optional(), Length(max=150)])
    year = IntegerField("Năm xuất bản", validators=[Optional(), NumberRange(min=1900, max=2100)])
    price = IntegerField("Giá bán (VNĐ)", validators=[DataRequired(message="Vui lòng nhập giá bán"), NumberRange(min=0)])
    stock = IntegerField("Số lượng tồn kho", validators=[DataRequired(message="Vui lòng nhập tồn kho"), NumberRange(min=0)])
    image = FileField("Ảnh bìa sách", validators=[FileAllowed(["jpg", "jpeg", "png", "webp"], "Chỉ chấp nhận file ảnh (jpg, png, webp)!")])
    description = TextAreaField("Mô tả nội dung", validators=[Optional()])