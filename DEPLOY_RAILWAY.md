# Deploy on Railway

1. Push this folder to GitHub (`.env`, `db.sqlite3`, `env/` are git-ignored).
2. Railway: New Project > Deploy from GitHub repo > pick the repo. `railway.json` supplies the build, migrate and start commands.
3. Add the database: in the project, New > Database > Add PostgreSQL.
4. Open the web service > Variables and add:

   | Variable | Value |
   |---|---|
   | `DATABASE_URL` | `${{Postgres.DATABASE_URL}}` (reference the Postgres service; use its actual service name) |
   | `DJANGO_DEBUG` | `0` |
   | `DJANGO_SECRET_KEY` | a long random string |
   | `SITE_URL` | `https://<your domain>` (set after step 5) |
   | `DJANGO_ALLOWED_HOSTS` | your custom domain, e.g. `amazedmind.com,www.amazedmind.com` (the `*.up.railway.app` host is added automatically) |

5. Service > Settings > Networking > Generate Domain (or add your custom domain). Then set `SITE_URL`.
6. Uploaded images: Service > Settings > Volumes > add a volume mounted at `/data`, then set `MEDIA_ROOT=/data/media`. (Or use Cloudflare R2/S3 via the `AWS_*` variables instead.)
7. Create your admin user. Easiest: on your PC, using the database's public URL from the Postgres service (Variables > `DATABASE_PUBLIC_URL`):

       set DATABASE_URL=<paste public url>
       python manage.py createsuperuser

   (macOS/Linux: `export DATABASE_URL=...`). Run `python manage.py seed_demo` the same way if you want demo content online.

Notes
- `DJANGO_DEBUG=0` must be set before the first build, so collectstatic and runtime agree.
- Migrations run before each deploy (`preDeployCommand`), so you do not run them by hand.
- Delete the Render files, they are not used on Railway: `render.yaml`, `build.sh`, `DEPLOY_RENDER.md`.
