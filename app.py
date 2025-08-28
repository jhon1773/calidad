from flask import Flask, render_template, request, flash
from config import Config
from models import db, ContactMessage
from datetime import datetime, timedelta

app = Flask(__name__)
app.config.from_object(Config)

# Inicializar SQLAlchemy
db.init_app(app)

# Crear tablas al inicio
with app.app_context():
    db.create_all()

@app.route("/")
def home():
    return render_template("index.html", titulo="APP Jinja y CSS", mensaje="App Flask con template base y CSS")

@app.route("/servicios")
def servicios():
    return render_template("servicios.html")

@app.route("/equipo")
def equipo():
    return render_template("equipo.html")

@app.route("/acerca")
def acerca():
    return render_template("acerca.html")

@app.route("/contacto", methods=["GET", "POST"])
def contacto():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip()
        celular = request.form.get("celular", "").strip()
        edad = request.form.get("edad", "").strip()
        mensaje = request.form.get("mensaje", "").strip()

        if not nombre or not correo or not mensaje:
            flash("Los campos nombre, correo y mensaje son obligatorios.", "danger")
            return render_template("contacto.html", enviado=False)

        # Convertir celular y edad a enteros si están presentes
        try:
            celular = int(celular) if celular else None
        except ValueError:
            celular = None
            
        try:
            edad = int(edad) if edad else None
        except ValueError:
            edad = None

        try:
            nuevo = ContactMessage(
                nombre=nombre, 
                correo=correo, 
                celular=celular,
                edad=edad,
                mensaje=mensaje
            )
            db.session.add(nuevo)
            db.session.commit()
            flash("Mensaje enviado correctamente.", "success")
            return render_template("contacto.html", enviado=True, nombre=nombre)
        except Exception as e:
            db.session.rollback()
            flash("Ocurrió un error guardando el mensaje. Inténtalo nuevamente.", "danger")
            return render_template("contacto.html", enviado=False)

    return render_template("contacto.html", enviado=False)

@app.route("/admin/contactos")
def admin_contactos():
    # --- Parámetros de filtro (GET) ---
    q = request.args.get("q", "", type=str).strip()               # correo (substring)
    celular_filter = request.args.get("celular", "", type=str).strip()  # celular exacto
    edad_min = request.args.get("edad_min", "", type=str).strip()       # edad mínima
    edad_max = request.args.get("edad_max", "", type=str).strip()       # edad máxima
    date_from_str = request.args.get("from", "", type=str).strip() # YYYY-MM-DD
    date_to_str = request.args.get("to", "", type=str).strip()     # YYYY-MM-DD

    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)

    query = ContactMessage.query

    # Filtro por correo (contiene)
    if q:
        query = query.filter(ContactMessage.correo.ilike(f"%{q}%"))

    # Filtro por celular (exacto)
    if celular_filter:
        try:
            celular_value = int(celular_filter)
            query = query.filter(ContactMessage.celular == celular_value)
        except ValueError:
            pass  # Ignorar si no es un número válido

    # Filtro por rango de edad
    if edad_min:
        try:
            edad_min_value = int(edad_min)
            query = query.filter(ContactMessage.edad >= edad_min_value)
        except ValueError:
            pass

    if edad_max:
        try:
            edad_max_value = int(edad_max)
            query = query.filter(ContactMessage.edad <= edad_max_value)
        except ValueError:
            pass

    # Filtro por fechas (incluyente)
    date_from = None
    date_to = None
    try:
        if date_from_str:
            date_from = datetime.strptime(date_from_str, "%Y-%m-%d")
            query = query.filter(ContactMessage.created_at >= date_from)
        if date_to_str:
            date_to = datetime.strptime(date_to_str, "%Y-%m-%d") + timedelta(days=1) - timedelta(microseconds=1)
            query = query.filter(ContactMessage.created_at <= date_to)
    except ValueError:
        pass

    query = query.order_by(ContactMessage.created_at.desc())

    # Paginación
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    items = pagination.items

    return render_template(
        "admin_contactos.html",
        items=items,
        pagination=pagination,
        q=q,
        celular_filter=celular_filter,
        edad_min=edad_min,
        edad_max=edad_max,
        date_from=date_from_str,
        date_to=date_to_str,
        per_page=per_page
    )

@app.route("/admin/contactos/delete/<int:message_id>", methods=["POST"])
def delete_contacto(message_id):
    try:
        contacto = ContactMessage.query.get_or_404(message_id)
        contacto.delete()  
        flash("Mensaje eliminado correctamente.", "success")
    except Exception as e:
        db.session.rollback()
        flash("Error al eliminar el mensaje.", "danger")

    return redirect("/admin/contactos")


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8080)