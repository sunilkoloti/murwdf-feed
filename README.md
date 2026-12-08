# murwdf-feed

Latest Facebook & X posts shown on [www.murwdf.org/connect](https://www.murwdf.org/connect) (updated automatically).

`posts.json` is read by the Connect page each time someone opens it. It is refreshed **automatically every day** by the GitHub Action in `.github/workflows/refresh.yml` (no computer needs to be on):

- **Facebook** – newest posts from the page via Facebook's official Graph API (free). Needs the repo secret `FB_PAGE_TOKEN` (a Page access token for MURWDFoundation).
- **X** – newest original posts via twitterapi.io (about ₹1/month at twice a week). Needs the repo secret `X_API_KEY`.

If a source fails or its secret is missing, the page keeps its current posts. Run it immediately from **Actions → Refresh Connect page posts → Run workflow**.

To feature a post by hand, edit `posts.json` here on GitHub — the website updates within about 10 minutes.
