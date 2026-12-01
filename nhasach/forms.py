from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, RadioField, SubmitField
from wtforms.validators import DataRequired, Optional, Email, Regexp, Length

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