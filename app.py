# written with the help of Claude (an AI assistant from Anthropic), from my requirements/comments. See DESIGN.md.

# app.py
# The main file of Mudra Trainer. It holds every route (web page) of the website.
#
# Pages:
#   /             home page
#   /register     make an account
#   /login        log in
#   /logout       log out
#   /learn        flip through all 28 mudras
#   /quiz         get a new quiz question
#   /answer       check the user's answer and save it
#   /stats        the user's accuracy for each mudra
#   /leaderboard  top users by correct answers

# Import random so we can pick random questions.
import random

# Import SQL from the CS50 library so Python can run SQL on our database (as in Finance).
from cs50 import SQL

# Import the Flask tools we use in our routes.
from flask import Flask, redirect, render_template, request, session

# Import Session so the logged-in user is remembered between page loads.
from flask_session import Session

# Import the password helpers: one to hash a password, one to check a password against a hash.
from werkzeug.security import check_password_hash, generate_password_hash

# Import our own helper functions from helpers.py.
from helpers import apology, login_required, make_choices, pick_weak_mudra

# Create the Flask application.
app = Flask(__name__)

# Store sessions on the server's disk, and do not keep them after the browser closes.
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"

# Turn on sessions for this app.
Session(app)

# Connect to the SQLite database file (made from schema.sql, filled by load_data.py).
db = SQL("sqlite:///mudra.db")


@app.after_request
def after_request(response):
    """Tell the browser not to save old copies of pages (same as in Finance)."""

    # Without this, the Back button could show an old quiz question.
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


@app.route("/")
def index():
    """Show the home page."""

    # The page itself decides what to show based on whether the user is logged in.
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Let a new user make an account."""

    # POST means the user pressed the "Register" button on the form.
    if request.method == "POST":

        # Read the three values the user typed into the form.
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        # Make sure the user filled in every box.
        if not username:
            return apology("must provide username")
        if not password:
            return apology("must provide password")
        if not confirmation:
            return apology("must confirm password")

        # Make sure the two passwords match.
        if password != confirmation:
            return apology("passwords do not match")

        # Turn the password into a hash. We never store the real password.
        hash = generate_password_hash(password)

        # Try to save the new user. The username column is UNIQUE, so a repeat username
        # makes db.execute raise a ValueError, which we catch below.
        try:
            user_id = db.execute(
                "INSERT INTO users (username, hash) VALUES (?, ?)", username, hash
            )
        except ValueError:
            return apology("username already taken")

        # Log the new user in right away by remembering their id in the session.
        session["user_id"] = user_id

        # Start their correct-answer streak at 0.
        session["streak"] = 0

        # Send them to the home page.
        return redirect("/")

    # Otherwise it was a GET request, so just show the empty form.
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Log a user in."""

    # Forget any user who was logged in before.
    session.clear()

    # POST means the user pressed the "Log in" button.
    if request.method == "POST":

        # Read what the user typed.
        username = request.form.get("username")
        password = request.form.get("password")

        # Make sure both boxes were filled in.
        if not username:
            return apology("must provide username")
        if not password:
            return apology("must provide password")

        # Look for a user with this username. "?" keeps the query safe from SQL injection.
        rows = db.execute("SELECT * FROM users WHERE username = ?", username)

        # We need exactly 1 matching row, and the password must match the stored hash.
        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], password):
            return apology("invalid username and/or password", 403)

        # Remember who is logged in, and start the streak at 0.
        session["user_id"] = rows[0]["id"]
        session["streak"] = 0

        # Send them to the home page.
        return redirect("/")

    # Otherwise it was a GET request, so show the login form.
    return render_template("login.html")


@app.route("/logout")
def logout():
    """Log the user out."""

    # Erase everything stored in the session, including user_id.
    session.clear()

    # Send them back to the home page.
    return redirect("/")


@app.route("/learn")
def learn():
    """Show every mudra as a card the user can click to flip."""

    # Get every mudra, in alphabetical order.
    mudras = db.execute("SELECT id, name, english, image, source FROM mudras ORDER BY name")

    # Get every meaning. Each row says which mudra it belongs to.
    meaning_rows = db.execute("SELECT mudra_id, text FROM meanings ORDER BY id")

    # This dictionary will map a mudra's id to a list of its meanings,
    # for example {1: ["cloud", "forest"], 2: ["tree", "crown"]}.
    meanings_by_mudra = {}

    # Go through every meaning row.
    for row in meaning_rows:

        # Which mudra does this meaning belong to?
        mudra_id = row["mudra_id"]

        # If this is the first meaning we see for that mudra, start an empty list for it.
        if mudra_id not in meanings_by_mudra:
            meanings_by_mudra[mudra_id] = []

        # Add this meaning to that mudra's list.
        meanings_by_mudra[mudra_id].append(row["text"])

    # Attach each mudra's list of meanings to the mudra itself, so the template can loop over it.
    for mudra in mudras:
        mudra["meanings"] = meanings_by_mudra.get(mudra["id"], [])

    # Show the Learn page.
    return render_template("learn.html", mudras=mudras)


@app.route("/quiz")
@login_required
def quiz():
    """Build one new quiz question and show it."""

    # Read which kind of quiz the user wants from the URL, e.g. /quiz?mode=meaning.
    # If they did not say, use "image".
    mode = request.args.get("mode", "image")

    # Only three modes exist. Reject anything else.
    if mode not in ["image", "meaning", "review"]:
        return apology("unknown quiz mode")

    # Get every mudra. We use this list to pick the right answer and the wrong answers.
    all_mudras = db.execute("SELECT id, name, image FROM mudras")

    # We need at least 4 mudras to show 4 choices.
    if len(all_mudras) < 4:
        return apology("not enough mudras loaded; run load_data.py")

    # --- Decide WHICH mudra to ask about, and WHAT KIND of question to ask ---

    # REVIEW mode: ask about a mudra the user is weak at.
    if mode == "review":

        # For every mudra, count how many times THIS user was asked (tries) and
        # how many they got right (right_count). LEFT JOIN keeps mudras that were
        # never asked, so brand new mudras still show up (with 0 tries).
        rows = db.execute(
            """SELECT mudras.id, COUNT(attempts.id) AS tries, SUM(attempts.correct) AS right_count
               FROM mudras
               LEFT JOIN attempts ON attempts.mudra_id = mudras.id AND attempts.user_id = ?
               GROUP BY mudras.id""",
            session["user_id"],
        )

        # Ask our helper function for the id of one weak mudra.
        weak_id = pick_weak_mudra(rows)

        # Find that mudra's full row in the list we already have.
        for mudra in all_mudras:
            if mudra["id"] == weak_id:
                correct_mudra = mudra

        # Use a photo question if this mudra has a photo and a coin flip says so.
        # Otherwise use a meaning question.
        if correct_mudra["image"] != "" and random.choice([True, False]):
            question_type = "image"
        else:
            question_type = "meaning"

    # IMAGE mode: show a photo and ask for the name.
    elif mode == "image":

        # Only mudras that have a photo can be asked about in this mode.
        with_photos = []
        for mudra in all_mudras:
            if mudra["image"] != "":
                with_photos.append(mudra)

        # If there are no photos yet, tell the user instead of crashing.
        if len(with_photos) == 0:
            return apology("no photos yet; try the meaning quiz")

        # Pick a random mudra that has a photo.
        correct_mudra = random.choice(with_photos)
        question_type = "image"

    # MEANING mode: show a meaning and ask for the name.
    else:

        # Any mudra can be asked about in this mode.
        correct_mudra = random.choice(all_mudras)
        question_type = "meaning"

    # --- Build the details of the question ---

    # For a meaning question, we need to pick one meaning to show.
    # For an image question there is no text prompt, so it stays empty.
    prompt = ""
    if question_type == "meaning":

        # Get all meanings for the chosen mudra.
        meanings = db.execute("SELECT text FROM meanings WHERE mudra_id = ?", correct_mudra["id"])

        # Pick one at random and keep just its text.
        prompt = random.choice(meanings)["text"]

    # Build the 4 answer choices (1 right, 3 wrong), already shuffled.
    choices = make_choices(correct_mudra, all_mudras)

    # Save the question in the SESSION, not in the web page.
    # That way the user cannot cheat by editing the page to change the right answer.
    session["question"] = {
        "type": question_type,
        "mode": mode,
        "mudra_id": correct_mudra["id"],
        "prompt": prompt,
        "image": correct_mudra["image"],
        "choices": choices,
    }

    # Show the quiz page with this question and the user's current streak.
    return render_template(
        "quiz.html", question=session["question"], streak=session.get("streak", 0)
    )


@app.route("/answer", methods=["POST"])
@login_required
def answer():
    """Check the answer the user picked, save it, and show the result."""

    # Get the question we saved in the session when we built the quiz page.
    question = session.get("question")

    # If there is no saved question (for example, they refreshed this page after
    # answering), send them to get a fresh one.
    if question is None:
        return redirect("/quiz")

    # Read which button the user clicked. Its value is the id of the mudra they chose.
    choice = request.form.get("choice")
    if not choice:
        return apology("must pick an answer")

    # Form values are text, so turn it into an integer. A bad value raises ValueError.
    try:
        choice_id = int(choice)
    except ValueError:
        return apology("invalid answer")

    # Make sure the chosen id was really one of the 4 choices we showed.
    valid = False
    for option in question["choices"]:
        if option["id"] == choice_id:
            valid = True
    if not valid:
        return apology("invalid answer")

    # Compare the chosen id with the right id stored in the session.
    # correct is 1 for right, 0 for wrong, to match the "correct" column.
    if choice_id == question["mudra_id"]:
        correct = 1
    else:
        correct = 0

    # Save this attempt in the database.
    db.execute(
        "INSERT INTO attempts (user_id, mudra_id, mode, correct) VALUES (?, ?, ?, ?)",
        session["user_id"],
        question["mudra_id"],
        question["type"],
        correct,
    )

    # Update the streak: add 1 if right, reset to 0 if wrong.
    if correct == 1:
        session["streak"] = session.get("streak", 0) + 1
    else:
        session["streak"] = 0

    # Look up the correct mudra so we can show its name, photo and meanings.
    mudra = db.execute(
        "SELECT id, name, english, image FROM mudras WHERE id = ?", question["mudra_id"]
    )[0]

    # Get all of that mudra's meanings to show as a mini lesson.
    meanings = db.execute("SELECT text FROM meanings WHERE mudra_id = ?", mudra["id"])

    # Remember which mode they were playing, so the "Next question" button keeps it.
    mode = question["mode"]

    # Clear the saved question, so pressing Refresh cannot answer it twice.
    session["question"] = None

    # Show the result page.
    return render_template(
        "answer.html",
        correct=correct,
        mudra=mudra,
        meanings=meanings,
        mode=mode,
        streak=session["streak"],
    )


@app.route("/stats")
@login_required
def stats():
    """Show this user's accuracy for every mudra."""

    # For every mudra, count this user's tries and correct answers.
    # LEFT JOIN keeps mudras that the user has never been asked about.
    rows = db.execute(
        """SELECT mudras.name, mudras.english, COUNT(attempts.id) AS tries,
                  SUM(attempts.correct) AS right_count
           FROM mudras
           LEFT JOIN attempts ON attempts.mudra_id = mudras.id AND attempts.user_id = ?
           GROUP BY mudras.id
           ORDER BY mudras.name""",
        session["user_id"],
    )

    # These will add up the totals across all mudras.
    total_tries = 0
    total_right = 0

    # Go through every row to fill in missing numbers and compute accuracy.
    for row in rows:

        # SUM gives None when there are no attempts, so change it to 0.
        if row["right_count"] is None:
            row["right_count"] = 0

        # Accuracy is only meaningful if the user has tried this mudra at least once.
        if row["tries"] > 0:
            row["accuracy"] = round(100 * row["right_count"] / row["tries"])
        else:
            row["accuracy"] = 0

        # Add to the running totals.
        total_tries += row["tries"]
        total_right += row["right_count"]

    # Overall accuracy across everything (avoid dividing by zero).
    if total_tries > 0:
        overall = round(100 * total_right / total_tries)
    else:
        overall = 0

    # Show the Stats page.
    return render_template(
        "stats.html",
        rows=rows,
        total_tries=total_tries,
        total_right=total_right,
        overall=overall,
    )


@app.route("/leaderboard")
def leaderboard():
    """Show the top 10 users by number of correct answers."""

    # JOIN connects each attempt to its user, GROUP BY makes one row per user.
    # ORDER BY puts the most correct answers first; ties go to whoever tried fewer times.
    rows = db.execute(
        """SELECT users.username, COUNT(attempts.id) AS tries,
                  SUM(attempts.correct) AS right_count
           FROM users
           JOIN attempts ON attempts.user_id = users.id
           GROUP BY users.id
           ORDER BY right_count DESC, tries ASC
           LIMIT 10"""
    )

    # Start counting ranks at 1.
    rank = 1

    # Add a rank and an accuracy percentage to every row.
    for row in rows:
        row["rank"] = rank
        row["accuracy"] = round(100 * row["right_count"] / row["tries"])
        rank += 1

    # Show the Leaderboard page.
    return render_template("leaderboard.html", rows=rows)
