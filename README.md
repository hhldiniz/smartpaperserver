# smartpaperserver

Flask application that searches public academic article repositories (ScienceDirect and SciELO), ranks the
results and keeps the search history of each registered user.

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
| `MONGODB_URI` | MongoDB connection string. Defaults to `localhost:27017`. |
| `DATABASE` | Database name. Defaults to `test`. |

## Tests

The tests use an in-memory MongoDB and make no network requests.

```sh
pip install -r requirements-dev.txt
python -m unittest discover -t . -s tests -p "*Tests.py"
```

## Known limitations

SciELO and ScienceDirect may answer automated requests with an anti-bot challenge (HTTP 403). A source that fails is
logged and returns no results; if all of them fail, the search responds with HTTP 502.
