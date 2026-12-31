# TwoTales backend

Python API for TwoTales, which generates short bilingual stories for language
learners. Any client can use it. This repo is the BACKEND ONLY: no client code or
tickets.

The backend verifies the user, checks credits, generates a story + quiz with an
LLM, and returns them. Clients save the stories they want to keep.

I know Python and TypeScript. Explain architectural choices in 1-2 sentences.

## How to work

Work is tracked in GitHub issues (`gh issue list`). One issue at a time.

1. Read the issue: `gh issue view <number>`. Check that the issues under
   "Depends on" are closed. If not, stop and tell me.
2. If it has the `needs decision` label, ask me the question in the issue.
   Never invent credit amounts, prices or the LLM provider.
3. Show a short plan (files, schema changes, tests) and WAIT for my approval.
4. Create a branch from `main`: `issue-<number>-short-name`.
5. Implement ONLY that issue. If you notice other work, tell me; don't do it.
6. Run all checks (see Commands) and fix every failure.
7. Open a pull request with `Closes #<number>`. Go through each "Done when" item
   and say how it was verified. Never merge it yourself.

Order: #1 to #3, then the core: #11, #28, #12. Then #4 to #10 and #13 to #17.
If an issue conflicts with this file, ask me.

## Stack

- Python (current stable), full type hints, uv
- FastAPI, Pydantic
- PostgreSQL, SQLAlchemy 2, Alembic
- Procrastinate for background jobs (uses PostgreSQL, no Redis)
- Firebase Admin SDK for authentication
- Ruff, mypy, pytest, Testcontainers
- Docker Compose for local development

One simple app plus one worker. No microservices. Check official docs instead of
guessing APIs or versions. Ask before adding a major dependency.

## Commands

Issue #1 creates the project; keep this list correct when something changes.

    docker compose up --build        # API, worker (from #9) and database
    uv run alembic upgrade head      # migrations
    uv run ruff check .
    uv run ruff format --check .
    uv run mypy .
    uv run pytest
    uv run python -m app.generation --help   # generate one story; calls the real AI

## Structure (target)

    app/
      main.py          FastAPI app
      config.py        settings from environment variables
      errors.py        error codes and handlers
      auth/            Firebase token verification, current user
      credits/         ledger, reserve, refund, usage
      stories/         endpoints, schemas, job, worker task
      generation/      StoryGenerator interface, fake and real implementations
      billing/         RevenueCat webhook
      db/              engine, session, models
    migrations/
    tests/

Routes stay thin: validate, call a service, return a response. Business logic
lives in services. Create folders only when an issue needs them.

## API contract

API clients depend on this. Do not change it without asking me.
JSON fields are camelCase; Python code is snake_case (Pydantic aliases).

| Endpoint                        | Result                                                     |
| ------------------------------- | ---------------------------------------------------------- |
| `GET /health`                   | 200 only if the database is reachable; no auth             |
| `GET /me/usage`                 | `{ creditsLeft, isPremium }`; guests get 0 credits         |
| `POST /stories/generate`        | 202 `{ generationId }`; requires `Idempotency-Key` header  |
| `GET /stories/generations/{id}` | `PENDING`, `DONE` + story + quiz, or `FAILED` + error code |
| `DELETE /me`                    | deletes backend data and the Firebase account              |
| `POST /webhooks/revenuecat`     | RevenueCat only; verify its authorization header           |

Generate request (trim text before checking length):

- `newLanguage` (being learned), `knownLanguage` (for the translation): `tr`, `fi`,
  `es`, `en`; must differ
- `level`: `A1`, `A2`, `B1`, `B2`, `C1`, `C2`; how hard the language is, not the length
- `length`: `short`, `medium`, `long`; about 20, 30 or 40 sentences, each with a translation
- `grammarTopic`: `PresentTense`, `PastTense`, `FutureTense`, `Adjectives`,
  `Adverbs`, `Prepositions`, `Pronouns`, `ModalVerbs`, `PassiveVoice`, `Conditionals`
- `title`: 3-60 characters; `description`: 10-500 characters

Story: `id`, `title`, `titleTranslation`, `level`, `newLanguage`, `knownLanguage`,
`coverImageUrl`,
`paragraphs[{ index, sentences[{ index, text, translation }] }]`

Quiz: 5 of `{ index, question, options[4], correctOptionIndex }`

- `text` and `title` are in the new language. `translation` and `titleTranslation`
  are in the known language.
- All indexes start at 0.

Errors always look like `{ code, message }`:
400 invalid input (not FastAPI's default 422), 401 bad token, 402 no credits,
403 guest, 404 not found or not the owner, 422 unsafe topic, 429 rate limited,
5xx server error.

## Authentication

- App endpoints need `Authorization: Bearer <Firebase ID token>`.
- Take the user id ONLY from the verified token, never from the body or URL.
- Guests are anonymous Firebase users. They cannot generate stories (403).
- Linking Google keeps the same uid; never grant the free credits twice.

## Credits

- The ledger is the source of truth: every grant, charge and refund is a row.
- One story costs one credit.
- Reserve the credit and create the job in ONE database transaction.
- Parallel requests must never overspend. Test this against real PostgreSQL.
- `Idempotency-Key` is unique per user: a retry returns the same job and never
  charges again.
- A failed generation is refunded exactly once.
- Credit amounts are configuration, not hardcoded.

## Story generation

Flow: check topic -> reserve credit and create job -> ONE LLM call -> validate ->
shuffle answers -> save -> `DONE`.

- Use ONE LLM call for story, translation and quiz. Do not split it.
- Use the provider's structured output with this shape, quiz LAST so the
  questions are based on the finished story:

      class SentencePair(BaseModel):
          text: str
          translation: str

      class Paragraph(BaseModel):
          sentences: list[SentencePair]

      class QuestionOutput(BaseModel):
          question: str
          correct_answer: str
          wrong_answers: list[str]     # exactly 3

      class StoryOutput(BaseModel):
          title: str
          title_translation: str
          paragraphs: list[Paragraph]
          quiz: list[QuestionOutput]   # exactly 5

- Our code, not the LLM, adds ids, indexes, level, languages and cover image. It
  also shuffles the options and sets `correctOptionIndex`.
- Quiz questions and answers are in the new language.
- Never split text on periods; sentence pairs come from the LLM as pairs.
- Validate counts, empty text and duplicate answers in our code too.
- Invalid output: retry once, then mark as `FAILED` and refund.
- All LLM code sits behind `StoryGenerator`. The fake is the default for local
  development and tests; tests never call a real LLM.
- Run generation in the Procrastinate worker, never in FastAPI
  `BackgroundTasks` (those jobs are lost on restart).
- Title and description are untrusted: keep them separate from instructions.
- Delete generated stories after 24 hours; keep the credit history.

## Security

- This repo is PUBLIC. Never commit secrets, `.env` files or the Firebase service
  account key. Only `.env.example` with placeholder values.
- Never log tokens, secrets, titles, descriptions or story text. Do log the
  generation id, duration, token count and cost.

## Tests

- Every issue includes tests for its "Done when" items.
- Use real PostgreSQL (Testcontainers), not SQLite.
- Use fakes for Firebase, RevenueCat and the LLM.

## Do not build

Cloud story sync, flashcard endpoints, email/password login, an admin panel, or
cover image generation. Ask before adding anything that has no issue.
