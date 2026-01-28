from flask import Flask, request, jsonify, render_template
import mysql.connector
import matplotlib.pyplot as plt
import io, base64

app = Flask(__name__)

# -------------------------
# DATABASE CONNECTION
# -------------------------
def create_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="sree@3008",
        database="zomato"
    )

# -------------------------
# HOME PAGE
# -------------------------
@app.route("/")
def home():
    return render_template("index.html")

# -------------------------
# PLACE ORDER
# -------------------------
@app.route("/place_order", methods=["POST"])
def place_order():
    try:
        data = request.get_json()
        cart = data["cart"]
        address = data["address"]
        user_id = 1  # hardcoded for simplicity

        if not cart or not address:
            return jsonify({"error": "Cart or address missing"}), 400

        conn = create_connection()
        cursor = conn.cursor()

        # Insert new order
        cursor.execute(
            "INSERT INTO orders (user_id, total_quantity, delivery_address) VALUES (%s, %s, %s)",
            (user_id, 0, address)
        )
        order_id = cursor.lastrowid

        total_qty = 0
        for item in cart:
            cursor.execute(
                "SELECT item_id, price FROM items WHERE item_name=%s",
                (item["name"],)
            )
            item_id, price = cursor.fetchone()

            cursor.execute("""
                INSERT INTO order_items (order_id, item_id, quantity, price)
                VALUES (%s, %s, %s, %s)
            """, (order_id, item_id, item["quantity"], price))

            total_qty += item["quantity"]

        cursor.execute(
            "UPDATE orders SET total_quantity=%s WHERE order_id=%s",
            (total_qty, order_id)
        )

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({"message": "Order placed"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# -------------------------
# DASHBOARD USING MATPLOTLIB
# -------------------------
def plot_bar_chart(data, title, xlabel, ylabel):
    if not data:  # Handle empty data
        return ""
    labels, values = zip(*data)
    plt.figure(figsize=(6,4))
    plt.bar(labels, values, color="#249E94")
    plt.title(title)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight')
    plt.close()
    buf.seek(0)
    return base64.b64encode(buf.getvalue()).decode('utf-8')

def plot_horizontal_bar_chart(data, title, xlabel, ylabel):
    if not data:
        return ""
    labels, values = zip(*data)
    plt.figure(figsize=(6,4))
    plt.barh(labels, values, color="#249E94")
    plt.title(title)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight')
    plt.close()
    buf.seek(0)
    return base64.b64encode(buf.getvalue()).decode('utf-8')

def plot_pie_chart(data, title):
    if not data:
        return ""
    labels, values = zip(*data)
    plt.figure(figsize=(6,4))
    colors = ['#249E94','#83e9d4','#a2f3e1','#56d9c1','#32c1ac']
    plt.pie(values, labels=labels, autopct='%1.1f%%', colors=colors[:len(labels)])
    plt.title(title)
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight')
    plt.close()
    buf.seek(0)
    return base64.b64encode(buf.getvalue()).decode('utf-8')

@app.route("/dashboard")
def dashboard():
    conn = create_connection()
    cursor = conn.cursor()

    # Total Revenue
    cursor.execute("SELECT IFNULL(SUM(quantity * price),0) FROM order_items")
    total_revenue = cursor.fetchone()[0]

    # Total Orders
    cursor.execute("SELECT COUNT(*) FROM orders")
    total_orders = cursor.fetchone()[0]

    # Top Selling Items
    cursor.execute("""
        SELECT i.item_name, SUM(oi.quantity) AS qty
        FROM order_items oi
        JOIN items i ON oi.item_id = i.item_id
        GROUP BY i.item_name
        ORDER BY qty DESC
        LIMIT 5
    """)
    top_items = cursor.fetchall()

    # Revenue per Item
    cursor.execute("""
        SELECT i.item_name, SUM(oi.quantity * oi.price) AS revenue
        FROM order_items oi
        JOIN items i ON oi.item_id = i.item_id
        GROUP BY i.item_name
    """)
    revenue_per_item = cursor.fetchall()

    # Quantity Share (Pie Chart)
    cursor.execute("""
        SELECT i.item_name, SUM(oi.quantity) AS total_qty
        FROM order_items oi
        JOIN items i ON oi.item_id = i.item_id
        GROUP BY i.item_name
    """)
    quantity_share = cursor.fetchall()

    cursor.close()
    conn.close()

    # Generate charts
    top_items_chart = plot_bar_chart(top_items, "Top Selling Items", "Items", "Quantity Sold")
    revenue_chart = plot_horizontal_bar_chart(revenue_per_item, "Revenue Per Item", "Revenue (₹)", "Items")
    pie_chart = plot_pie_chart(quantity_share, "Order Quantity Share")

    return render_template("dashboard_matplotlib.html",
                           total_revenue=total_revenue,
                           total_orders=total_orders,
                           top_items_chart=top_items_chart,
                           revenue_chart=revenue_chart,
                           pie_chart=pie_chart)

# -------------------------
# OTHER API ENDPOINTS (Optional)
# -------------------------
@app.route("/api/total-revenue")
def api_total_revenue():
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT IFNULL(SUM(quantity * price),0) FROM order_items")
    total = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return jsonify({"total": total})

@app.route("/api/total-orders")
def api_total_orders():
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM orders")
    total = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return jsonify({"total": total})

# -------------------------
# RUN APP
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)
