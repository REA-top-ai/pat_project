from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from dotenv import load_dotenv

load_dotenv()

import databases as db
import api_client
import ai_client
import os
import google_auth

app = Flask(__name__)
app.secret_key = os.urandom(24)




@app.route("/", methods=["GET", "POST"])
def index():
    # Если уже вошёл — сразу на поиск
    if "user_id" in session:
        return redirect(url_for("search_page"))
    return render_template("index.html")



@app.route("/auth/login")
def auth_login():
    google_url = google_auth.get_google_auth_url(
        os.environ.get("GOOGLE_CLIENT_ID"),
        os.environ.get("GOOGLE_REDIRECT_URI")
        )
    
    return redirect(google_url)


@app.route("/auth/callback")
def auth_callback():
    error = request.args.get("error")
    if error:
        return render_template("index.html", error=f"Ошибка входа: {error}")

    code = request.args.get("code")
    if not code:
        return render_template("index.html", error="Google не вернул код")

    user_info = google_auth.handle_callback(code)
    if not user_info:
        return render_template("index.html", error="Не удалось получить данные от Google")

    user = db.get_or_create_google_user(
        google_id=user_info.get("google_id"),
        email=user_info.get("email"),
        name=user_info.get("name"),
    )

    session["user_id"]  = user.id
    session["username"] = user.username
    session["email"]    = user.email

    return redirect(url_for("search_page"))

@app.route("/search", methods=["GET", "POST"])
def search_page():
    if "user_id" not in session:
        return redirect(url_for("index"))

    user_id  = session["user_id"]
    username = session["username"]
    history  = db.get_user_history(user_id)

    if request.method == "POST":
        query = request.form.get("query", "").strip()

        if not query:
            return render_template(
                "search.html",
                username=username,
                history=history,
                error="Введи имя для поиска",
            )

        search_record  = db.save_search(user_id, query)
        search_results = api_client.merge_results(query)

        return render_template(
            "search.html",
            username=username,
            history=history,
            results=search_results,
            search_id=search_record.id,
            query=query,
        )

    return render_template("search.html", username=username, history=history)



@app.route("/summary/<search_id>", methods=["POST"])
def generate_summary(search_id):
    if "user_id" not in session:
        return jsonify({"error": "Не авторизован"}), 401

    data = request.get_json()
    search_results = data.get("search_results")

    if not search_results:
        return jsonify({"error": "Нет данных для анализа"}), 400

    try:
        summary_text = ai_client.generate_summary(search_results)
        db.save_summary(search_id, summary_text)
        return jsonify({"summary": summary_text})
    except Exception as e:
        print(f"AI error: {e}")
        return jsonify({"error": str(e)}), 500



@app.route("/summary-person", methods=["POST"])
def summary_person():
    if "user_id" not in session:
        return jsonify({"error": "Не авторизован"}), 401

    data   = request.get_json()
    person = data.get("person")
    name   = data.get("name", "")

    if not person:
        return jsonify({"error": "Нет данных"}), 400

    try:
        search_record = db.save_search(session["user_id"], name)
        summary_text  = ai_client.generate_summary({"query": name, "person": person})
        db.save_summary(search_record.id, summary_text)
        return jsonify({"summary": summary_text})
    except Exception as e:
        print(f"AI person error: {e}")
        return jsonify({"error": str(e)}), 500



@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))



if __name__ == "__main__":
    app.run(debug=True, port=5000)