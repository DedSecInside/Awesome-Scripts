import requests
import random
import json
import sqlite3
import os
import sys

# Use an environment variable for the OMDb API key if available.
# If not set, this falls back to the key present in the original file.
API_KEY = os.getenv("OMDB_API_KEY", "6096630")


def does_movie_exist(conn, imdb_id):
    """
    Return True if the movie already exists in the movies_watched table.

    Args:
        conn: sqlite3.Connection
        imdb_id: (str) IMDb ID like 'tt0123456'
    """
    c = conn.cursor()
    c.execute('SELECT 1 FROM movies_watched WHERE imdb_id=?', (imdb_id,))
    return c.fetchone() is not None


def get_a_movie(conn):
    """
    Fetch a random movie from OMDb by generating a random IMDb ID and
    querying the OMDb API until a valid movie (Response == 'True') is found
    that isn't already recorded in the DB.

    Args:
        conn: sqlite3.Connection

    Returns:
        dict: The movie JSON returned by OMDb.
    """
    while True:
        id_num = str(random.randint(0, 9999999)).rjust(7, '0')
        imdb_id = "tt" + id_num

        if does_movie_exist(conn, imdb_id):
            # Skip movies we've already saved
            continue

        try:
            resp = requests.get(f"http://www.omdbapi.com/?i={imdb_id}&apikey={API_KEY}", timeout=5)
            resp.raise_for_status()
            movie = resp.json()
        except Exception:
            # network error or invalid json; try again
            continue

        # OMDb returns {"Response":"False","Error":"..."} for not found
        if movie.get("Response", "False") != "True":
            continue

        # Basic validity check
        if not movie.get('Title') or not movie.get('imdbID'):
            continue

        return movie


def create_table_if_not_exists(conn):
    """
    Create movies_watched table if it doesn't exist.
    """
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS movies_watched (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            imdb_id TEXT UNIQUE
        );
        """
    )
    conn.commit()


def insert_into_table(conn, imdb_id):
    """
    Insert an imdb_id into the movies_watched table (ignores duplicates).
    """
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO movies_watched (imdb_id) VALUES (?)", (imdb_id,))
    conn.commit()


def main():
    db_path = os.getenv('MOVIE_DB_PATH', 'movie.db')
    conn = sqlite3.connect(db_path)
    create_table_if_not_exists(conn)

    movie = get_a_movie(conn)

    # Print a compact summary for debugging
    print(json.dumps(movie, indent=2))

    title = movie.get('Title', 'Unknown')
    rating = movie.get('imdbRating', 'N/A')
    imdb_id = movie.get('imdbID', '')

    try:
        choice = input(f"Do you like this movie? Name: {title} Rating: {rating} Id: {imdb_id} [y/N] ")
    except KeyboardInterrupt:
        print('\nAborted by user')
        conn.close()
        sys.exit(1)

    if choice and choice.lower().startswith('y'):
        insert_into_table(conn, imdb_id)

    conn.close()


if __name__ == '__main__':
    main()
