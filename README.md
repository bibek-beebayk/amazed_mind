# Amazed Mind

Blog-first website for the Amazed Mind channel (amazing facts and stories). Django 5, PostgreSQL, server-rendered templates, a little vanilla JS.

## Run locally

```bash
python -m venv venv
venv\Scripts\activate          # Windows   (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # macOS/Linux: cp .env.example .env
python manage.py migrate
python manage.py seed_demo     # demo topics, articles, videos, facts
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000 and the admin at http://127.0.0.1:8000/admin/.

With `DB_NAME` empty in `.env` it uses SQLite. To use PostgreSQL, create a database and fill in the `DB_*` values.

## Writing an article (admin)

Body is Markdown. Use `##` for sections (they become the table of contents). Callout box:

```
!!! tip "Did you know?"
    Text of the callout, indented by 4 spaces.
```

Other fields: key takeaways (one per line), sources (one per line), optional related video, optional widget (Birthday paradox slider). Without a cover image a coloured pattern is generated in the topic colour.

## Videos

Add videos in the admin (YouTube ID only), or import them:

```bash
python manage.py sync_youtube   # needs YOUTUBE_API_KEY and YOUTUBE_CHANNEL_ID (UC...) in .env
```

The seeded `DEMOVIDEO..` entries are placeholders. Delete them after importing real ones.

## Deploy (gunicorn + whitenoise)

```bash
DJANGO_DEBUG=0 python manage.py collectstatic --noinput
gunicorn config.wsgi --bind 0.0.0.0:8000
```

Set `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `SITE_URL` (https://...) and the DB variables in the environment. Serve `/media/` (uploaded covers) from your web server or object storage.

## Layout

- `content/` articles, topics, videos, facts, pages, feeds, sitemap, management commands
- `newsletter/` subscriber signup (stored in the DB, exportable as CSV from the admin; no emails sent yet)
- `templates/`, `static/css/main.css`, `static/js/main.js`
