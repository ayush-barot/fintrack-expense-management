# Web application

React and TypeScript frontend with responsive sidebar, registration, login, overview, transaction CRUD, category CRUD/defaults, monthly budgets and threshold alerts. Charts use CSS bars and native progress indicators. INR display is a single-currency presentation convention; no currency conversion. Tokens are stored only in memory, so refresh or expiry requires signing in again. Sign in, initialize categories in Categories, then add transactions and budgets.

Local frontend defaults to http://localhost:8000. Set VITE_API_URL at build time for deployment; configure CORS_ORIGINS on the backend to allow the deployed frontend origin. The frontend uses CSS rather than Tailwind and Recharts at this stage. CSV features and runtime/browser verification are pending.
