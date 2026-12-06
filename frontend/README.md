# Frontend

The **actual application UI** lives here. Flask serves `templates/index.html`, `static/style.css` and `static/app.js` directly. No JavaScript build, external fonts, CDN or API key is needed.

- `templates/`: Jinja views for sign-in and role-scoped dashboards.
- `static/`: responsive CSS and API-connected JavaScript.
- `preview/`: offline demo with synthetic data. Open `preview/index.html` in a browser. Use the role links to explore each view. The preview does not authenticate users or persist real data; administrative writes and exports are disabled. Run the Flask backend for real authentication and database operations.

See the repository README for startup steps.
