import csv, io, os, secrets, sqlite3
from flask import Flask, Response, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inventory.db")
# movement type -> effect on stock (ADJUST keeps the sign the user types)
TYPES = {"IN": 1, "OUT": -1, "RETURN FROM CUSTOMER": 1, "RETURN TO SUPPLIER": -1, "ADJUST": 1}
ACCESS = {"admin": ["dashboard", "products", "stock", "suppliers", "report", "users"],
          "storekeeper": ["dashboard", "products", "stock", "suppliers", "report"],
          "viewer": ["dashboard", "report"]}
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT, role TEXT);
CREATE TABLE IF NOT EXISTS suppliers(id INTEGER PRIMARY KEY, name TEXT UNIQUE, phone TEXT);
CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, sku TEXT UNIQUE, name TEXT, category TEXT, unit TEXT,
  price REAL CHECK(price>=0), reorder_level INTEGER, qty INTEGER DEFAULT 0 CHECK(qty>=0), active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS movements(id INTEGER PRIMARY KEY, product_id INTEGER, supplier_id INTEGER, type TEXT,
  qty INTEGER, ref TEXT, username TEXT, created_at TEXT DEFAULT (datetime('now','localtime')));
CREATE INDEX IF NOT EXISTS idx_mov ON movements(product_id, created_at);
"""

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close(_):
    if "db" in g:
        g.db.close()

def rows(sql, *args):
    return db().execute(sql, args).fetchall()

def add_user(con, name, password, role):
    con.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)", (name, generate_password_hash(password), role))

def init_db():
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    if not con.execute("SELECT 1 FROM users").fetchone():
        for name, role in [("admin", "admin"), ("store", "storekeeper"), ("viewer", "viewer")]:
            add_user(con, name, name + "123", role)
    con.commit()
    con.close()

@app.before_request
def guard():
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST" and request.form.get("csrf") != session["csrf"]:
        abort(403)

def report_rows():
    a = request.args
    sql = """SELECT m.created_at, p.sku, p.name, m.type, m.qty, s.name, m.ref, m.username FROM movements m
             JOIN products p ON p.id=m.product_id LEFT JOIN suppliers s ON s.id=m.supplier_id WHERE 1=1"""
    args = []
    for key, clause in [("from", "date(m.created_at)>=?"), ("to", "date(m.created_at)<=?"),
                        ("product", "p.id=?"), ("supplier", "s.id=?"), ("type", "m.type=?")]:
        if a.get(key):
            sql += " AND " + clause
            args.append(a[key])
    return rows(sql + " ORDER BY m.id DESC", *args)

def save(page, f):
    con = db()
    if page == "products":
        if f.get("archive"):
            con.execute("UPDATE products SET active=0 WHERE id=?", (f["archive"],))
        else:  # saving an existing SKU updates it
            price, level = float(f["price"]), int(f["reorder"])
            if price < 0 or level < 0:
                raise ValueError("Price and reorder level cannot be negative.")
            con.execute("""INSERT INTO products(sku,name,category,unit,price,reorder_level) VALUES(?,?,?,?,?,?)
              ON CONFLICT(sku) DO UPDATE SET name=excluded.name, category=excluded.category, unit=excluded.unit,
              price=excluded.price, reorder_level=excluded.reorder_level, active=1""",
              (f["sku"].strip().upper(), f["name"], f["category"], f["unit"], price, level))
    elif page == "suppliers":
        con.execute("INSERT INTO suppliers(name,phone) VALUES(?,?)", (f["name"].strip(), f["phone"]))
    elif page == "users":
        if len(f["password"]) < 6 or f["role"] not in ACCESS:
            raise ValueError("Password needs at least 6 characters.")
        add_user(con, f["username"].strip(), f["password"], f["role"])
    elif page == "stock":
        kind, qty, ref = f["type"], int(f["qty"]), f["ref"].strip()
        if kind not in TYPES or qty == 0 or (qty < 0 and kind != "ADJUST") or not ref:
            raise ValueError("Enter a valid quantity and a reference or reason.")
        change = qty * TYPES[kind]
        # conditional update: stock can never go below zero, even with two requests at once
        cur = con.execute("UPDATE products SET qty=qty+? WHERE id=? AND active=1 AND qty+?>=0", (change, f["product"], change))
        if not cur.rowcount:
            raise ValueError("Not enough stock.")
        con.execute("INSERT INTO movements(product_id,supplier_id,type,qty,ref,username) VALUES(?,?,?,?,?,?)",
                    (f["product"], f.get("supplier") or None, kind, change, ref, session["user"]))
    con.commit()

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        found = rows("SELECT * FROM users WHERE username=?", request.form["username"])
        if found and check_password_hash(found[0]["password_hash"], request.form["password"]):
            session.clear()
            session.update(user=found[0]["username"], role=found[0]["role"])
            return redirect("/")
        flash("Wrong username or password.")
    return render_template("app.html", page="login")

@app.post("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/", defaults={"page": "dashboard"}, methods=["GET", "POST"])
@app.route("/<page>", methods=["GET", "POST"])
def show(page):
    if "user" not in session:
        return redirect("/login")
    allowed = ACCESS[session["role"]]
    if page not in allowed:
        abort(403)
    if request.method == "POST":
        try:
            save(page, request.form)
            flash("Saved.")
        except ValueError as error:
            db().rollback()
            flash(str(error))
        except sqlite3.IntegrityError:
            db().rollback()
            flash("That record already exists.")
        return redirect(url_for("show", page=page))
    products = rows("SELECT * FROM products WHERE active=1 ORDER BY name")
    return render_template("app.html", page=page, nav=allowed, types=TYPES, roles=ACCESS, products=products,
        low=[p for p in products if p["qty"] <= p["reorder_level"]],
        value=sum(p["qty"] * p["price"] for p in products),
        today=rows("SELECT COUNT(*) FROM movements WHERE date(created_at)=date('now','localtime')")[0][0],
        suppliers=rows("SELECT * FROM suppliers ORDER BY name"),
        users=rows("SELECT username, role FROM users"), moves=report_rows())

@app.get("/export.csv")
def export():
    if "user" not in session:
        return redirect("/login")
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Time", "SKU", "Product", "Type", "Qty", "Supplier", "Reference", "User"])
    for r in report_rows():
        # block spreadsheet formula injection
        writer.writerow(["'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v for v in r])
    return Response("\ufeff" + out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=stock-report.csv"})

init_db()
if __name__ == "__main__":
    app.run()
