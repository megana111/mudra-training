# written with the help of Claude (an AI assistant from Anthropic), from my requirements/comments. See DESIGN.md.

# helpers.py
# Small reusable functions that app.py calls.
# Keeping them here keeps app.py shorter and easier to read.

# Import random so we can shuffle lists and pick random items.
import random

# Import wraps, which helps our login_required decorator behave like the original function.
from functools import wraps

# Import the Flask tools these helpers need (same ones as in Finance).
from flask import redirect, render_template, session


def apology(message, code=400):
    """Show an error page with a message, and send back an error status code."""

    # Render error.html, passing it the message and the code to display.
    # Returning the code as a second value sets the HTTP status (e.g. 400).
    return render_template("error.html", message=message, code=code), code


def login_required(f):
    """Decorator: only let logged-in users reach a route (same idea as in Finance)."""

    # @wraps keeps the original function's name so Flask does not get confused.
    @wraps(f)
    def decorated_function(*args, **kwargs):

        # session.get returns None if "user_id" was never stored, meaning nobody is logged in.
        if session.get("user_id") is None:

            # Send them to the login page instead of the page they asked for.
            return redirect("/login")

        # Otherwise they are logged in, so run the real route function.
        return f(*args, **kwargs)

    # Give back the new, protected version of the function.
    return decorated_function


def make_choices(correct_mudra, all_mudras):
    """Return a shuffled list of 4 choices: the right mudra plus 3 wrong ones."""

    # This list will hold every mudra EXCEPT the correct one.
    others = []

    # Look at every mudra in the database.
    for mudra in all_mudras:

        # Skip the correct mudra, because it is not a wrong answer.
        if mudra["id"] != correct_mudra["id"]:

            # Keep only the id and name, because that is all the quiz page needs.
            others.append({"id": mudra["id"], "name": mudra["name"]})

    # Shuffle the wrong answers so we do not always pick the same three.
    random.shuffle(others)

    # Slice off the first 3 wrong answers.
    choices = others[:3]

    # Add the correct answer to the list.
    choices.append({"id": correct_mudra["id"], "name": correct_mudra["name"]})

    # Shuffle again so the correct answer is not always in the last spot.
    random.shuffle(choices)

    # Give the 4 choices back to the route.
    return choices


def get_score(item):
    """Return the score of one item. sorted() uses this to know what to sort by."""

    # Each item is a dictionary like {"id": 3, "score": 0.33}.
    return item["score"]


def pick_weak_mudra(rows):
    """Pick the id of a mudra the user is weak at (used by Review mode).

    rows is a list of dictionaries from SQL, one per mudra, with keys:
    id, tries (how many times asked), right_count (how many times correct).
    """

    # This list will hold one dictionary per mudra: its id and its score.
    scored = []

    # Go through every mudra's row.
    for row in rows:

        # How many times the user has been asked about this mudra.
        tries = row["tries"]

        # How many of those they got right.
        # SUM() gives None (no value) if the user was never asked, so change None to 0.
        right = row["right_count"]
        if right is None:
            right = 0

        # Score = (right + 1) / (tries + 2).
        # Adding 1 and 2 means a mudra never asked about starts at 0.5 instead of
        # dividing by zero. A low score means the user is weak at it.
        score = (right + 1) / (tries + 2)

        # Save this mudra's id and score.
        scored.append({"id": row["id"], "score": score})

    # Sort so the LOWEST scores (weakest mudras) come first.
    # key=get_score tells sorted() to compare the "score" values.
    scored = sorted(scored, key=get_score)

    # Keep only the 5 weakest mudras.
    weakest = scored[:5]

    # Pick one of those 5 at random, so Review does not repeat the same one every time.
    chosen = random.choice(weakest)

    # Return just its id.
    return chosen["id"]
