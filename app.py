from flask import Flask, render_template, request, session, redirect, url_for
import sqlite3
import os

app = Flask(__name__)
@app.route("/health")
def health():
    return "OK"

app.secret_key = "my_super_secret_key"




ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "1234"




def init_db():
    print("DB PATH:", os.path.abspath("database.db"))

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        total INTEGER
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        name TEXT,
        price INTEGER,
        qty INTEGER
    )
    """)

    conn.commit()
    conn.close()

@app.before_first_request
def initialize_database():
    init_db()






# Fake food data (like database)
food_items = [
    {"name": "Pizza", "price": 250, "image": "pizza.jpg"},
    {"name": "Burger", "price": 150, "image": "burger.jpg"},
    {"name": "Pasta", "price": 200, "image": "pasta.jpg"},
    {"name": "Biryani", "price": 300, "image": "biryani.jpg"}
]



@app.route("/")
def home():
    return render_template("home.html")

@app.route("/menu")
def menu():
    return render_template("menu.html", foods=food_items)
@app.route("/order/<food_name>")
def order(food_name):
    selected_food = None

    for food in food_items:
        if food["name"] == food_name:
            selected_food = food
            break

    return render_template("order.html", food=selected_food)
@app.route("/confirm", methods=["POST"])
def confirm():
    food_name = request.form["food_name"]
    food_price = request.form["food_price"]
    customer_name = request.form["customer_name"]
    phone = request.form["phone"]
    address = request.form["address"]

    return render_template(
        "confirm.html",
        food_name=food_name,
        food_price=food_price,
        customer_name=customer_name,
        phone=phone,
        address=address
    )
def get_cart():
    if "cart" not in session or not isinstance(session["cart"], dict):
        session["cart"] = {}
    return session["cart"]


@app.route("/add-to-cart/<food_name>")
def add_to_cart(food_name):
    cart = get_cart()

    for food in food_items:
        if food["name"] == food_name:
            if food_name in cart:
                cart[food_name]["qty"] += 1
            else:
                cart[food_name] = {
                    "name": food["name"],
                    "price": food["price"],
                    "qty": 1
                }
            break

    session["cart"] = cart
    return redirect(url_for("view_cart"))



@app.route("/cart")
def view_cart():
    cart = get_cart()
    total = sum(item["price"] * item["qty"] for item in cart.values())
    return render_template("cart.html", cart=cart, total=total)


@app.route("/checkout")
def checkout():
    cart = get_cart()
    total = sum(item["price"] * item["qty"] for item in cart.values())
    return render_template("checkout.html", cart=cart, total=total)


@app.route("/remove/<food_name>")
def remove_item(food_name):
    cart = get_cart()
    if food_name in cart:
        del cart[food_name]
    session["cart"] = cart
    return redirect(url_for("view_cart"))

@app.route("/place-order")
def place_order():
    cart = get_cart()

    total = sum(item["price"] * item["qty"] for item in cart.values())
    db_path = os.path.join(os.path.dirname(__file__), "database.db")
    conn = sqlite3.connect(db_path)

    
    cursor = conn.cursor()

    # Insert order
    cursor.execute("INSERT INTO orders (total) VALUES (?)", (total,))
    order_id = cursor.lastrowid

    # Insert order items
    for item in cart.values():
        cursor.execute(
            "INSERT INTO order_items (order_id, name, price, qty) VALUES (?, ?, ?, ?)",
            (order_id, item["name"], item["price"], item["qty"])
        )

    conn.commit()
    conn.close()

    session.pop("cart", None)
    return render_template("success.html")

@app.route("/admin")
def admin():
    if not session.get("admin"):
        return redirect(url_for("login"))

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("""
SELECT orders.id, orders.total, order_items.name, order_items.qty
FROM orders
JOIN order_items ON orders.id = order_items.order_id
""")

    orders = cursor.fetchall()
    conn.close()

    return render_template("admin.html", orders=orders)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin"))
        else:
            return "Invalid credentials"

    return render_template("login.html")

@app.route("/debug-db")
def debug_db():
    db_path = os.path.join(os.path.dirname(__file__), "database.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()

    conn.close()
    return str(tables)



if __name__ == "__main__":
    app.run(debug=True)

