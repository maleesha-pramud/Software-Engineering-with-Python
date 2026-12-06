# Pagebound

A small library system: members search the catalogue, borrow and return books, and see their own loans.
Python standard library only, with SQLite. Built one incident at a time; the story is in `LOG.md`.

## Run it

    python server.py                 # http://127.0.0.1:8000, fresh demo data each start
    python tryit.py GET v1/books q=Dune

| Setting | Default | What it does |
|---|---|---|
| `PORT` | `8000` | the port to listen on |
| `HOST` | `127.0.0.1` | `0.0.0.0` in the container |
| `DB_PATH` | `pagebound.db` | the database file (tests use their own) |
| `MAIL_HOST` | not set | a mail server for loan emails; without it, emails go to `sent_emails.log` |

Or in Docker: `docker build -t pagebound .` then `docker run -p 8000:8000 pagebound`.

## The API (version 1)

| Method and path | Who | What |
|---|---|---|
| `POST /v1/sessions` | anyone | log in: `{"name", "password"}` gives a token |
| `DELETE /v1/sessions` | logged in | log out |
| `GET /v1/books?q=&limit=&offset=` | anyone | search, 20 per page (at most 100), with a `next` link |
| `GET /v1/books/<id>` | anyone | one book |
| `POST /v1/loans` | logged in | borrow `{"book_id"}` as yourself |
| `POST /v1/returns` | anyone | return `{"loan_id"}` |
| `GET /v1/members/<name>/loans` | that member, or an admin | open loans |

Send the token as `Authorization: Bearer <token>`. Every error looks like
`{"error": {"code": "...", "message": "..."}}`. The routes without `/v1` are kept for old app versions,
and will be removed in v2.0.

## Check it

    python -m pytest -q          # unit, schema, race and real-server tests
    python ci_local.py           # the same steps as CI (.github/workflows/ci.yml)
    python release_check.py      # everything, plus two live servers: run it before you tag

## Security

See `docs/threats.md` for the threat model, what is fixed, and the open risks we accept.
Found a problem? Tell the maintainers privately first, not in a public issue.
