# FastAPI Blog

A small blog application built with FastAPI, SQLAlchemy, Jinja2 templates, and SQLite. The project exposes a JSON API for users and posts, and also renders server-side HTML pages for browsing posts in the browser.

## Features

- Create, read, update, and delete blog posts through REST endpoints
- Create, list, update, and retrieve users
- Server-rendered pages for the home feed, single post view, and user post listings
- SQLite database with SQLAlchemy ORM models
- Static asset support for CSS, icons, and profile images
- Custom error handling for API and HTML requests

## Tech Stack

- Python 3.12+
- FastAPI
- SQLAlchemy 2.x
- Jinja2 templates
- SQLite

## Project Structure

```text
.
|-- main.py              # FastAPI app, web routes, exception handlers
|-- database.py          # SQLAlchemy engine, session, base model
|-- models.py            # ORM models for users and posts
|-- schemas.py           # Pydantic request/response schemas
|-- routers/
|   |-- posts.py         # Post API routes
|   `-- users.py         # User API routes
|-- templates/           # Jinja2 HTML templates
|-- static/              # CSS, icons, manifest, default profile image
|-- media/               # Uploaded or custom media assets
`-- blog.db              # Local SQLite database
```

## Requirements

- Python 3.12 or newer
- `uv` recommended, or `pip`

## Installation

### Using `uv`

```bash
uv sync
```

### Using `pip`

```bash
python -m venv .venv
.venv\Scripts\activate
pip install fastapi[standard] sqlalchemy
```

## Running the Application

Start the development server with:

```bash
uv run fastapi dev main.py
```

Or with Uvicorn directly:

```bash
uvicorn main:app --reload
```

Once the server is running, open:

- App UI: `http://127.0.0.1:8000/`
- OpenAPI docs: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## Database

The app uses a local SQLite database at `blog.db`.

Tables are created automatically on startup:

```python
Base.metadata.create_all(bind=engine)
```

No separate migration workflow is configured in this repository.

## Data Model

### User

- `id`
- `username`
- `email`
- `image_file`

Each user can have many posts.

### Post

- `id`
- `title`
- `content`
- `user_id`
- `date_posted`

Each post belongs to one user.

## API Overview

All API routes are mounted under the `/api` prefix.

### Posts

- `GET /api/posts` - List all posts
- `GET /api/posts/{post_id}` - Get one post
- `POST /api/posts` - Create a post
- `PUT /api/posts/{post_id}` - Replace a post
- `PATCH /api/posts/{post_id}` - Partially update a post
- `DELETE /api/posts/{post_id}` - Delete a post

Example request:

```json
{
  "title": "My first post",
  "content": "Hello from FastAPI",
  "user_id": 1
}
```

### Users

- `GET /api/users` - List all users
- `GET /api/users/{user_id}` - Get one user
- `GET /api/users/{user_id}/posts` - List posts by a user
- `POST /api/users` - Create a user
- `PATCH /api/users/{user_id}` - Update a user

Example request:

```json
{
  "username": "miles",
  "email": "miles@example.com"
}
```

## Web Pages

The app also serves HTML pages outside the API:

- `/` and `/posts` - Home page with post feed
- `/posts/{post_id}` - Single post page
- `/users/{user_id}/posts` - Posts by a specific user

## Static and Media Files

- `/static` serves CSS, icons, JavaScript, and the default profile image
- `/media` serves user media assets

If a user does not have a custom profile image, the app falls back to:

```text
/static/profile_pics/default.jpg
```

## Error Handling

The application returns:

- JSON error responses for `/api` requests
- Rendered `error.html` pages for browser routes

Validation errors on API requests return HTTP `422`.

## Notes

- Authentication is not implemented yet
- Database migrations are not set up yet
- The UI is rendered with Jinja templates and Bootstrap
