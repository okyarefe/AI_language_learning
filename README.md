# TwoTales backend

[![CI](https://github.com/okyarefe/AI_language_learning/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/okyarefe/AI_language_learning/actions/workflows/ci.yml)

Python API that generates short bilingual stories and quizzes for language
learners. Any client can use it.

## Start

You need [Docker](https://docs.docker.com/get-started/get-docker/). Then run:

    docker compose up --build

This starts PostgreSQL, applies the migrations and starts the API.

- Health check: http://localhost:8000/health
- API docs: http://localhost:8000/docs

`/health` returns 200 when the database is reachable and 503 when it is not.

Stop with `docker compose down`. Add `-v` to also delete the local database.

## Develop

You also need [uv](https://docs.astral.sh/uv/getting-started/installation/), which
installs the right Python version for you.

    uv sync
    cp .env.example .env

Checks (the tests start their own PostgreSQL, so Docker must be running):

    uv run ruff check .
    uv run ruff format --check .
    uv run mypy .
    uv run pytest

GitHub Actions runs the same checks on every pull request. They must pass before
a pull request can be merged into `main`.

Migrations (the database from Docker Compose must be running):

    uv run alembic upgrade head
    uv run alembic revision --autogenerate -m "describe the change"

## Generate a story

Put your `OPENAI_API_KEY` in `.env`, then run this in Git Bash:

    uv run python -m app.generation --new fi --known en --level A1 --topic PastTense \
        --title "A day in Oulu" --description "Two friends visit the market."

This calls OpenAI and costs a little money. Add `--length medium` or `--length long`
for a longer story, or use `--help` to see every option.

Or through the API: set `DEV_ROUTES=true` in `.env`, run `uv run fastapi dev`, and send
a request from `http/stories.http` with the VS Code extension REST Client.

## Configuration

Settings come from environment variables, or from `.env` outside Docker.

| Variable            | Used by        | Description                                           |
| ------------------- | -------------- | ----------------------------------------------------- |
| `DATABASE_URL`      | API, Alembic   | Required. Starts with `postgresql+psycopg://`         |
| `STORY_PROVIDER`    | Generation     | AI provider. Default: `openai`                        |
| `STORY_MODEL`       | Generation     | AI model. Default: `gpt-6-luna`                       |
| `STORY_MAX_COST_USD`| Generation     | Most one story may cost. Default: `0.01`              |
| `OPENAI_API_KEY`    | Generation     | Required to generate stories                          |
| `DEV_ROUTES`        | API            | Turns on `/dev` routes, which have no login           |
| `POSTGRES_USER`     | Docker Compose | Local database user                                   |
| `POSTGRES_PASSWORD` | Docker Compose | Local database password; use only URL-safe characters |
| `POSTGRES_DB`       | Docker Compose | Local database name                                   |

Docker Compose has local defaults, so it also works without a `.env` file.
Never commit `.env` or any other secret.

## License

Public for portfolio purposes, not open source. All rights reserved; see the
`LICENSE` file.
