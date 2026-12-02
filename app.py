
import os
import sqlite3

from flask import (
    Flask, render_template, abort,
    request, redirect, session, flash
)

from flask_wtf import FlaskForm
from flask_wtf.csrf import CSRFProtect
from wtforms import StringField, PasswordField
from wtforms.validators import DataRequired


app = Flask(__name__)

# Security configuration
app.config["SECRET_KEY"] = "d716c3b7325594bc4024204b53ec0f02b1991662cfee388af645b8f23b47416d"

if not app.config["SECRET_KEY"]:
    raise RuntimeError("SECRET_KEY environment variable is missing")

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Enable CSRF protection
csrf = CSRFProtect(app)


# Login Form
class LoginForm(FlaskForm):
    username = StringField(
        "Username",
        validators=[DataRequired()]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired()]
    )


# Database connection
def get_db():
    conn = sqlite3.connect("shop.db")
    conn.row_factory = sqlite3.Row
    return conn


# Homepage
@app.route("/")
def index():
    db = get_db()
    products = db.execute(
        "SELECT * FROM products"
    ).fetchall()
    db.close()

    return render_template(
        "index.html",
        products=products
    )


# Product details
@app.route("/product/<int:product_id>")
def product(product_id):
    db = get_db()

    item = db.execute(
        "SELECT * FROM products WHERE id = ?",
        (product_id,)
    ).fetchone()

    reviews = db.execute(
        "SELECT * FROM reviews WHERE product_id = ? ORDER BY id DESC",
        (product_id,)
    ).fetchall()

    db.close()

    if item is None:
        abort(404)

    return render_template(
        "product.html",
        product=item,
        reviews=reviews
    )


# Registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        db = get_db()

        try:
            db.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, password)
            )

            db.commit()
            flash("Registration successful. Please login.")
            return redirect("/login")

        except sqlite3.IntegrityError:
            flash("Username already exists.")

        finally:
            db.close()

    return render_template("register.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()

    if form.validate_on_submit():

        username = form.username.data
        password = form.password.data

        db = get_db()

        try:
            # Parameterized query: SQL Injection protection
            fetch_query = "SELECT * FROM users WHERE username = ? AND password = ?"

            user = db.execute(
                fetch_query,
                (username, password)
            ).fetchone()

        finally:
            db.close()

        if user:
            session.clear()

            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            return redirect("/")

        flash("Invalid username or password.")

    return render_template(
        "login.html",
        form=form
    )


# Search
@app.route("/search")
def search():
    q = request.args.get("q", "")

    db = get_db()

    results = db.execute(
        "SELECT * FROM products WHERE name LIKE ?",
        ("%" + q + "%",)
    ).fetchall()

    db.close()

    return render_template(
        "search.html",
        q=q,
        results=results
    )


# Add review
@app.route("/product/<int:product_id>/review", methods=["POST"])
def add_review(product_id):
    if "username" not in session:
        flash("Review ke liye login karo.")
        return redirect("/login")

    comment = request.form["comment"]

    db = get_db()

    db.execute(
        """
        INSERT INTO reviews (product_id, username, comment)
        VALUES (?, ?, ?)
        """,
        (product_id, session["username"], comment)
    )

    db.commit()
    db.close()

    return redirect(f"/product/{product_id}")


# Logout
@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect("/")


# Cart items
def get_cart_items():
    cart = session.get("cart", {})
    items = []
    total = 0

    db = get_db()

    for pid, qty in cart.items():

        p = db.execute(
            "SELECT * FROM products WHERE id = ?",
            (pid,)
        ).fetchone()

        if p:
            subtotal = p["price"] * qty
            total += subtotal

            items.append({
                "id": p["id"],
                "name": p["name"],
                "price": p["price"],
                "qty": qty,
                "subtotal": subtotal
            })

    db.close()

    return items, total


# Add to cart
@app.route("/add_to_cart/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    cart = session.get("cart", {})

    key = str(product_id)
    cart[key] = cart.get(key, 0) + 1

    session["cart"] = cart

    flash("Cart me add ho gaya.")

    return redirect("/cart")


# Cart
@app.route("/cart")
def cart():
    items, total = get_cart_items()

    return render_template(
        "cart.html",
        items=items,
        total=total
    )


# Remove from cart
@app.route("/remove_from_cart/<int:product_id>", methods=["POST"])
def remove_from_cart(product_id):
    cart = session.get("cart", {})

    cart.pop(str(product_id), None)

    session["cart"] = cart

    return redirect("/cart")


# Checkout
@app.route("/checkout", methods=["POST"])
def checkout():
    if "user_id" not in session:
        flash("Checkout ke liye login karo.")
        return redirect("/login")

    items, total = get_cart_items()

    if not items:
        flash("Cart khali hai.")
        return redirect("/cart")

    address = request.form["address"]

    db = get_db()

    cur = db.execute(
        """
        INSERT INTO orders (user_id, total, address)
        VALUES (?, ?, ?)
        """,
        (session["user_id"], total, address)
    )

    order_id = cur.lastrowid

    for i in items:
        db.execute(
            """
            INSERT INTO order_items
            (order_id, product_name, price, qty)
            VALUES (?, ?, ?, ?)
            """,
            (order_id, i["name"], i["price"], i["qty"])
        )

    db.commit()
    db.close()

    session["cart"] = {}

    flash("Order place ho gaya!")

    return redirect(f"/order/{order_id}")


# Orders
@app.route("/orders")
def orders():
    if "user_id" not in session:
        return redirect("/login")

    db = get_db()

    rows = db.execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC",
        (session["user_id"],)
    ).fetchall()

    db.close()

    return render_template(
        "orders.html",
        orders=rows
    )


# Order details
@app.route("/order/<int:order_id>")
def order_detail(order_id):
    if "user_id" not in session:
        return redirect("/login")

    db = get_db()

    # Ownership verification
    order = db.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, session["user_id"])
    ).fetchone()

    if order is None:
        db.close()
        abort(404)

    items = db.execute(
        "SELECT * FROM order_items WHERE order_id = ?",
        (order_id,)
    ).fetchall()

    db.close()

    return render_template(
        "order.html",
        order=order,
        items=items
    )


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
