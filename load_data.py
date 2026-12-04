# written with the help of Claude (an AI assistant from Anthropic), from my requirements/comments. See DESIGN.md.

# load_data.py
# Reads mudras.csv and fills the "mudras" and "meanings" tables.

# Run it with:  python load_data.py
# You can run it again any time (for example after adding more photos).
# Each mudra gets the SAME id every time (its row number in the CSV), so the
# attempts that users already saved still point at the right mudra.

# Import the csv library so we can read mudras.csv (like in the DNA problem set).
import csv

# Import SQL from the CS50 library so Python can talk to our SQLite database.
from cs50 import SQL

# Connect to the database file we made with schema.sql.
db = SQL("sqlite:///mudra.db")

# Erase old rows first, so running this file twice does not make duplicates.
# Meanings go first because they point at mudras.
db.execute("DELETE FROM meanings")
db.execute("DELETE FROM mudras")

# This counter becomes each mudra's id: 1 for the first row, 2 for the second, etc.
mudra_id = 1

# These two counters let us print a summary at the end.
photo_count = 0
meaning_count = 0

# Open the CSV file for reading.
with open("mudras.csv") as file:

    # DictReader turns each row into a dictionary, using the header row as the keys.
    reader = csv.DictReader(file)

    # Go through the CSV one row (one mudra) at a time.
    for row in reader:

        # Get the photo file name from this row, e.g. "pataka.jpg".
        image = row["image"]

        # Only check for the file if the CSV actually lists a photo name.
        if image != "":

            # Try to open the photo file. "rb" means read as raw bytes.
            try:
                photo = open("static/images/" + image, "rb")

                # If we got here the file exists, so close it and count it.
                photo.close()
                photo_count += 1

            # If the file does not exist, Python raises FileNotFoundError.
            except FileNotFoundError:

                # Store an empty name so the app knows this mudra has no photo yet.
                image = ""

        # Insert this mudra into the mudras table.
        # The ? placeholders keep the query safe from SQL injection (separates code from user data).
        db.execute(
            "INSERT INTO mudras (id, name, english, image, source) VALUES (?, ?, ?, ?, ?)",
            mudra_id,
            row["name"],
            row["english"],
            image,
            row["source"],
        )

        # The meanings column looks like "cloud;forest;river".
        # split(";") turns it into a list: ["cloud", "forest", "river"].
        meanings = row["meanings"].split(";")

        # Insert each meaning as its own row in the meanings table.
        for meaning in meanings:

            # strip() removes any extra spaces around the text.
            db.execute(
                "INSERT INTO meanings (mudra_id, text) VALUES (?, ?)",
                mudra_id,
                meaning.strip(),
            )
            meaning_count += 1

        # Move on to the next id for the next mudra.
        mudra_id += 1

# Print a short summary so we can see that it worked.
print("Loaded", mudra_id - 1, "mudras and", meaning_count, "meanings.")
print(photo_count, "of", mudra_id - 1, "mudras have a photo in static/images/.")
