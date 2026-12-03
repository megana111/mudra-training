# Design

This file explains how Mudra Trainer is built and why.

## Overview

Mudra Trainer is a Flask web app backed by a SQLite database. Python does the logic, SQL stores the data, Jinja fills in the HTML, Bootstrap does the styling, and a little JavaScript powers the Learn page.

**Files and what each one does**

- `app.py`: all the routes: `index()`, `register()`, `login()`, `logout()`, `learn()`, `quiz()`, `answer()`, `stats()`, and `leaderboard()`.
- `helpers.py`: `apology()` (error page), `login_required()` (decorator), `make_choices()` (builds 4 answer choices), `pick_weak_mudra()` (chooses what Review asks about), and `get_score()` (the sort key for `pick_weak_mudra()`).
- `schema.sql`: the tables `users`, `mudras`, `meanings`, and `attempts`, plus an index on `attempts.user_id`.
- `mudras.csv` and `load_data.py`: the content (28 mudras, their English names, their meanings, their photo file names) and the script that loads it.
- `templates/`: `layout.html` is the shared frame; every other page extends it.
- `static/script.js`: card flipping and live search on the Learn page.
- `static/styles.css`: a few small styles on top of Bootstrap.

**How a quiz works from start to finish**

1. The user clicks a quiz link, which requests `/quiz?mode=image`, `mode=meaning`, or `mode=review`.
2. `quiz()` picks a mudra and a question type, then calls `make_choices()` to get 1 right and 3 wrong answers.
3. `quiz()` saves the whole question in `session["question"]` and renders `quiz.html`.
4. Each answer button is a form submit that POSTs `choice=<mudra id>` to `/answer`.
5. `answer()` compares that id with the one in the session, inserts a row into `attempts`, updates `session["streak"]`, and renders `answer.html`.
6. `answer()` sets `session["question"]` to `None`, so refreshing the page cannot answer the same question twice.

**Database**

- `users(id, username, hash)`
- `mudras(id, name, english, image, source)`
- `meanings(id, mudra_id, text)`, where one mudra has many meanings
- `attempts(id, user_id, mudra_id, mode, correct, time)`, one row per answer

## Key design decisions

### 1. The right answer lives in the session, not in the page

**What I chose:** `quiz()` stores the question, including the correct `mudra_id`, in `session["question"]`. The page only gets the 4 choices. `answer()` checks the submitted id against the session, and also checks that the submitted id was one of the 4 choices that was shown.

**Alternative:** put the correct id in a hidden form field, which would be simpler code.

**Why:** a hidden field can be edited in the browser's inspector, so a user could mark any answer as correct and fake their leaderboard score. The session is stored on the server, so the user cannot change it.

**Tradeoff:** the app now depends on session state. If a user opens two quiz tabs, only the newest question is valid, and answering the older one is rejected with an error. I accepted that because it only affects an unusual case.

### 2. Meanings are a separate table, not one column

**What I chose:** `meanings` is its own table with a `mudra_id` foreign key. Each meaning is one row. In `mudras.csv` the meanings are written as one text like `cloud;forest;river`, and `load_data.py` splits them with `split(";")`.

**Alternative:** store all meanings in one text column of `mudras` and split them every time.

**Why:** the Meaning quiz needs to pick one meaning at random, and the stats and Learn pages need the full list. With separate rows, a query like `SELECT text FROM meanings WHERE mudra_id = ?` returns exactly what the quiz needs, and each meaning is a single clean value. It also lets me add a meaning without editing a long string.

**Tradeoff:** more tables and one extra query on the Learn page. `learn()` runs two queries and joins the results in Python using a dictionary (`meanings_by_mudra`) instead of one big SQL join. I did that so each mudra shows up once, with its meanings as a list, which is easy to loop over in Jinja.

### 3. Review mode scores each mudra with `(right + 1) / (tries + 2)`

**What I chose:** `pick_weak_mudra()` gives every mudra a score and sorts so the lowest scores come first. It keeps the 5 lowest and picks one at random. The SQL query behind it uses `LEFT JOIN` so mudras the user has never been asked about still appear.

**Alternative:** plain accuracy, `right / tries`.

**Why:** plain accuracy divides by zero for a mudra that was never asked, and treats 1 out of 1 the same as 20 out of 20. Adding 1 to the top and 2 to the bottom means a new mudra starts at 0.5, one miss drops it to about 0.33, and one correct answer lifts it to about 0.67. So Review mixes in new mudras and shows the missed ones more often, without being stuck on one.

**Tradeoff:** the formula is a simple rule of thumb, not a real learning model. Picking randomly from the 5 weakest also means Review will not always return the single worst mudra. I chose that on purpose so it does not repeat the same question.

### 4. Plain forms and buttons instead of JavaScript for the quiz

**What I chose:** each answer is an HTML `<button>` inside a form that POSTs to `/answer`. JavaScript is only used on the Learn page.

**Alternative:** check answers with JavaScript and update the page without reloading.

**Why:** doing it with forms keeps all the answer-checking on the server, which supports decision 1, and every answer goes through one route that always saves to the database. It also needs less code to maintain.

**Tradeoff:** each answer reloads the page, so the quiz feels less smooth than a one-page app.

### 5. Photos are optional, and `load_data.py` checks which ones exist

**What I chose:** `load_data.py` tries to `open()` each photo and stores an empty string in `mudras.image` if the file is missing. The Photo quiz only asks about mudras where `image != ""`, and templates show a gray box when there is no photo.

**Alternative:** assume every photo exists.

**Why:** the site never shows a broken image, and I could build and test everything before all 28 photos were ready.

**Tradeoff:** after adding a photo you must run `load_data.py` again. It keeps each mudra's id the same by using its row number in the CSV, so saved attempts still point to the right mudra. The cost is that the CSV order should not be changed once users exist.

## A challenge I overcame

TODO: write this in your own words after you run the project in cs50.dev. The course asks for a real bug or problem that took effort: what the symptom was, how you found the cause, and how you fixed it. Use something that actually happened to you while testing. Things worth checking for are a quiz question that has two correct answers because two mudras share a meaning, a Stats page error caused by `SUM()` returning `None` for a mudra with no attempts, and the Photo quiz when `static/images/` is empty.

## Looking back

**What I would do differently**

- Start with the database design and the data before any pages. The data (28 mudras and their meanings) is the heart of the project, and checking it against my own dance training took more care than writing routes.
- Use my own photos from the start instead of finding photos online, to avoid license questions and to be sure each hand position is accurate.

**What I would add with more time**

- The 24 two-hand mudras (*samyuta hastas*).
- A "name to meaning" quiz and a timed mode.
- Recognizing a mudra from a webcam. I left this out because it needs tools beyond what we learned in CS50.

## AI disclosure

**Tools used:** Claude (an AI assistant from Anthropic).

**What I used it for:**
- Writing sections of the code based on the comments I outlined and prompts given. Some of the requirements I gave it include making sure to follow every comment (so it works as I want it to) as well as to make sure I understand the code first.
- Writing and running tests for the routes, and editing this documentation.

Examples

1.I talked about my interests in energy and sustainability, and also in dance. I got a list of options, didn't like any of them, and then came up with the dance mudra training idea myseld. I picked the mudra idea because I have trained in Kuchipudi for 13 years, so I can judge the content.
2. The first plan used a webcam to detect mudras, but I realized I did not learn that and had to be able to explain every line, so I explained my capabilities and scope. The plan changed to flashcards, quizzes, and a SQL database, which is what the project is now.
3. For each file that I figured I needed, I planned out in the form of comments what I want the code to do. I then prompted Claude to turn it into code and explain very step so I could approve and make sure I udnerstand the code. I then ran it and tested it.

Which parts are AI-generated: most of the code was written as follows: I add specific comments for what each chunk of code should do. Then, Claude code generated the code based on the topics I know. Then, I check to make sure I actually know what eahc line means (and that it macthes my comments). There were a few lines i had to edit here (ex. changing the output in app.py from "error" to a more specific line like "must provide username" and "must provide password". AI-generated code, therefore, was included in `app.py`, `helpers.py`, `load_data.py`, `schema.sql`, `static/script.js`, `static/styles.css`, and the templates. The mudra meanings in `mudras.csv` was explained and written by me and then refined by Claude ot be easier to udnerstand (because some of the meanings are deeply connected to dance itself with telugu words).

**Photos:** found online. The credit for each is in the `source` column of `mudras.csv`
