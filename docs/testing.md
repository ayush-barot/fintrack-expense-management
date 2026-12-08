# Testing

GitHub Actions runs backend pytest, PostgreSQL migrations (including downgrade and upgrade), Alembic metadata drift check, TypeScript/Vite production build and a Chromium Playwright flow. CI credentials are disposable test-only values.

To reproduce backend tests: install backend requirements and run python -m pytest from backend. Set RUN_POSTGRES_TESTS=1 with a disposable migrated PostgreSQL database and test JWT secret to include the real database test.

For browser testing, install frontend dependencies, run npx playwright install chromium, and run npm run test:e2e with DATABASE_URL and JWT_SECRET pointing to a disposable database. Playwright starts both servers.

CI is configured, but passing results must be checked in GitHub Actions before deployment. This is continuous integration, not automatic production deployment.
