# murwdf-feed

Latest Facebook & X posts shown on [www.murwdf.org/connect](https://www.murwdf.org/connect) (updated automatically).

`posts.json` is read by the Connect page each time someone opens it. A scheduled Claude task refreshes it on the 1st and 15th of each month with the newest posts from [facebook.com/MURWDFoundation](https://www.facebook.com/MURWDFoundation) and [x.com/MURWDFoundation](https://x.com/MURWDFoundation).

- `facebook[].id` – the post's `pfbid…` id; `h` – embed height in pixels at 480px wide
- `x[].id` – the post's status id; `date` and `summary` are shown only if the X embed can't load

To feature a post by hand, edit `posts.json` here on GitHub (newest first) — the website updates within about 10 minutes, no upload needed.
