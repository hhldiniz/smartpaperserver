# smartpaperserver

Flask application that searches academic articles in [OpenAlex](https://openalex.org), ranks the results and keeps the search history of each registered user.

## Running

Requires Python 3.11.5 or newer and a MongoDB server.

```sh
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
SECRET_KEY=change-me gunicorn smartpaperserver:app
```

| Variable | Description |
| --- | --- |
| `SECRET_KEY` | Signs the session cookies. Set it in production to a long random value, for example the output of `python -c "import secrets; print(secrets.token_hex(32))"`. Without it a random key is used: users are logged out on every restart, and logins do not work with more than one worker. |
| `OPENALEX_API_KEY` | OpenAlex API key, free at <https://openalex.org/settings/api-key>. Set it in production: without it OpenAlex allows few searches per day and refuses some of them (HTTP 429) when it is under load. |
| `MONGODB_URI` | MongoDB connection string. Defaults to `localhost:27017`. |
| `DATABASE` | Database name. Defaults to `test`. |

## Tests

The tests use an in-memory MongoDB and make no network requests.

```sh
pip install -r requirements-dev.txt
python -m unittest discover -t . -s tests -p "*Tests.py"
```

## Search errors

When OpenAlex cannot be reached or refuses the request (for example, because of its rate limits), the reason is
logged and the search responds with HTTP 502.
