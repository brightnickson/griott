# Deploy GRIOT with Vercel and Render

## Hosting layout

- Vercel serves the Next.js frontend from the `frontend/` directory.
- Render runs the FastAPI web service and the Celery background worker from the same backend Docker image.
- Render provides PostgreSQL and a private Key Value service for Redis-compatible queues.
- The root `render.yaml` defines the Render services, database, shared environment variables, and database migration command.

## Before deploying

1. Create a private GitHub repository and push the project source. The project root must include `render.yaml`.
2. Confirm `.env` is excluded by `.gitignore`. Do not commit local credentials or send the Brave API key in chat.
3. In Render, create a Blueprint from the repository and review the resource plans and costs before applying it. The background worker needs an always-on worker instance, and the Blueprint's free Redis plan has no persistence; choose a suitable persistent PostgreSQL plan for an ongoing demo.
4. Enter the Brave Search API key when Render prompts for `BRAVE_SEARCH_API_KEY`.
5. After creating the Vercel project, set `CORS_ORIGINS` in the Render shared environment group to a JSON array containing the exact production Vercel origin, for example `["https://griot-example.vercel.app"]`. Add a custom domain origin too if one is configured.
6. Deploy the Render API and worker, then set the Vercel environment variable `NEXT_PUBLIC_API_URL` to the Render API base URL, such as `https://griot-api.onrender.com`.
7. Set the Vercel project root directory to `frontend/`, use the Next.js framework preset, and deploy. The frontend build consumes `NEXT_PUBLIC_API_URL`.
8. Verify `https://<render-api-host>/health`, sign in through the Vercel site, and run a small search. Confirm the Render worker logs show the queued task completing.

## Runtime configuration

The API and worker share `DATABASE_URL`, `SECRET_KEY`, `BRAVE_SEARCH_API_KEY`, `REDIS_HOST`, and `REDIS_PORT`. The worker derives separate Redis database URLs for the Celery broker and result backend. PostgreSQL URLs supplied as `postgres://` or `postgresql://` are normalized to SQLAlchemy's `asyncpg` driver.

The Render API service listens on Render's assigned `$PORT`. Its pre-deploy command runs `alembic upgrade head`; migrations are included in the Docker image.

## Production checks

- Keep PostgreSQL and Key Value private to Render services.
- Keep `DEBUG=false` and `CREATE_TABLES=false`.
- Use the generated `SECRET_KEY`; never use the development default.
- Restrict open account registration before inviting external users.
- Keep the API documentation endpoints private or disabled if the demo should not expose them.
- Review service plans, database backups, data retention, and crawler compliance before using real customer data.
