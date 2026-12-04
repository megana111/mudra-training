-- written with the help of Claude (an AI assistant from Anthropic), from my requirements/comments. See DESIGN.md.

-- schema.sql
-- Creates the four tables used by Mudra Trainer.
-- Run it once with:  sqlite3 mudra.db < schema.sql

-- users: one row per person who registers.
CREATE TABLE users (
    -- Unique number for each user (primary key).
    id INTEGER,
    -- The username they chose. UNIQUE means no two users can share one.
    username TEXT NOT NULL UNIQUE,
    -- The HASHED password (we never store the real password).
    hash TEXT NOT NULL,
    PRIMARY KEY(id)
);

-- mudras: one row per hand gesture (28 rows once the data is loaded).
CREATE TABLE mudras (
    -- Unique number for each mudra.
    id INTEGER,
    -- Sanskrit name, e.g. "Pataka".
    name TEXT NOT NULL,
    -- English meaning of the name, e.g. "Flag".
    english TEXT NOT NULL,
    -- File name of the photo inside static/images/. Empty text means "no photo yet".
    image TEXT NOT NULL DEFAULT '',
    -- Where the photo came from (credit), shown on the Learn page.
    source TEXT NOT NULL DEFAULT '',
    PRIMARY KEY(id)
);

-- meanings: one row per meaning. One mudra has MANY meanings (one-to-many).
CREATE TABLE meanings (
    -- Unique number for each meaning.
    id INTEGER,
    -- Which mudra this meaning belongs to (points to mudras.id).
    mudra_id INTEGER NOT NULL,
    -- The meaning itself, e.g. "river".
    text TEXT NOT NULL,
    PRIMARY KEY(id),
    FOREIGN KEY(mudra_id) REFERENCES mudras(id)
);

-- attempts: one row every time a user answers a quiz question.
CREATE TABLE attempts (
    -- Unique number for each attempt.
    id INTEGER,
    -- Who answered (points to users.id).
    user_id INTEGER NOT NULL,
    -- Which mudra the question was about (points to mudras.id).
    mudra_id INTEGER NOT NULL,
    -- Which kind of question it was: "image" or "meaning".
    mode TEXT NOT NULL,
    -- 1 if the answer was right, 0 if it was wrong. CHECK blocks any other value.
    correct INTEGER NOT NULL CHECK (correct IN (0, 1)),
    -- When it happened. The database fills this in automatically.
    time TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(id),
    FOREIGN KEY(user_id) REFERENCES users(id),
    FOREIGN KEY(mudra_id) REFERENCES mudras(id)
);

-- An index makes "find all attempts for this user" fast.
-- We do that query on every Stats page and every Review question.
CREATE INDEX attempts_user_index ON attempts (user_id);
