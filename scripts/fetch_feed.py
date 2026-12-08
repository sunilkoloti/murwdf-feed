#!/usr/bin/env python3
"""Refresh posts.json for www.murwdf.org/connect.

Runs in GitHub Actions (see .github/workflows/refresh.yml). Standard library only.

  FB_PAGE_TOKEN  Facebook Page access token for the MURWDFoundation page (repo secret)
  X_API_KEY      twitterapi.io API key (repo secret, optional)
  FETCH_X        "1" to fetch X this run (the workflow sets it on Mondays and Thursdays)

A source that fails or has no secret keeps its current posts: this script never
empties the page. It writes posts.json only when something changed, plus a weekly
"checked" stamp so GitHub keeps the scheduled workflow enabled.
"""
import html, json, os, re, sys, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta

FEED = os.path.join(os.path.dirname(__file__), '..', 'posts.json')
IST = timezone(timedelta(hours=5, minutes=30))
GRAPH = 'https://graph.facebook.com/v21.0'
KEEP = 6


def get_json(url, headers=None):
    req = urllib.request.Request(url, headers={'User-Agent': 'murwdf-feed/1.0', **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def nice_date(dt):
    return f'{dt.day} {dt.strftime("%b %Y")}'


def clean(text, limit):
    text = re.sub(r'\s+', ' ', html.unescape(text or '')).strip()
    return text if len(text) <= limit else text[:limit - 1].rsplit(' ', 1)[0] + '…'


# ---------------- Facebook (official Graph API, free) ----------------
def fetch_facebook(token):
    fields = 'id,message,created_time,permalink_url,full_picture,status_type'
    url = f'{GRAPH}/me/posts?' + urllib.parse.urlencode({'fields': fields, 'limit': 15, 'access_token': token})
    data = get_json(url).get('data', [])
    posts = []
    for p in data:
        msg = (p.get('message') or '').strip()
        if not msg and not p.get('full_picture'):
            continue  # profile/cover updates and empty shares
        dt = datetime.fromisoformat(p['created_time'].replace('+0000', '+00:00')).astimezone(IST)
        posts.append({
            'id': p['id'],
            'url': p.get('permalink_url') or f'https://www.facebook.com/{p["id"]}',
            'date': nice_date(dt),
            'time': dt.isoformat(),
            'message': clean(msg, 600),
            'picture': p.get('full_picture') or '',
        })
        if len(posts) == KEEP:
            break
    return posts


# ---------------- X (twitterapi.io, ~$0.003 per call) ----------------
def substantive(text):
    rest = re.sub(r'https?://\S+|[@#]\w+', ' ', text or '')
    return len(re.sub(r'\W+', '', rest)) >= 25


def parse_x_date(s):
    for fmt in ('%a %b %d %H:%M:%S %z %Y', None):
        try:
            return (datetime.strptime(s, fmt) if fmt else datetime.fromisoformat(s.replace('Z', '+00:00'))).astimezone(IST)
        except Exception:
            pass
    return None


def fetch_x(key):
    url = 'https://api.twitterapi.io/twitter/user/last_tweets?' + urllib.parse.urlencode(
        {'userName': 'MURWDFoundation', 'includeReplies': 'false'})
    j = get_json(url, {'X-API-Key': key})
    tweets = j.get('tweets') or (j.get('data') or {}).get('tweets') or []
    out = []
    for t in tweets:
        text = t.get('text') or t.get('full_text') or ''
        if t.get('isReply') or t.get('retweeted_tweet') or text.startswith('RT @'):
            continue
        author = ((t.get('author') or {}).get('userName') or 'MURWDFoundation')
        if author.lower() != 'murwdfoundation' or not substantive(text):
            continue
        dt = parse_x_date(t.get('createdAt') or '')
        out.append({'id': str(t['id']), 'date': nice_date(dt) if dt else '', 'summary': clean(text, 220)})
        if len(out) == KEEP:
            break
    return out


def main():
    feed = json.load(open(FEED, encoding='utf-8'))
    before = json.dumps(feed, sort_keys=True)
    status = []

    token = os.environ.get('FB_PAGE_TOKEN', '').strip()
    if token:
        try:
            fb = fetch_facebook(token)
            if fb:
                feed['facebook'] = fb
                status.append(f'facebook: {len(fb)} posts, newest {fb[0]["date"]}')
            else:
                status.append('facebook: API returned no posts, kept existing')
        except Exception as e:  # keep existing posts on any error
            status.append(f'facebook: ERROR {type(e).__name__}: {str(e)[:200]} (kept existing)')
    else:
        status.append('facebook: no FB_PAGE_TOKEN secret, kept existing')

    key = os.environ.get('X_API_KEY', '').strip()
    if key and os.environ.get('FETCH_X', '1') == '1':
        try:
            x = fetch_x(key)
            if x:
                # newest first; top up with older posts already on the page so it always shows KEEP posts
                ids = {p['id'] for p in x}
                x += [p for p in feed.get('x', []) if p.get('id') not in ids][:KEEP - len(x)]
                feed['x'] = x
                status.append(f'x: {len(x)} posts, newest {x[0]["date"]}')
            else:
                status.append('x: API returned no original posts, kept existing')
        except Exception as e:
            status.append(f'x: ERROR {type(e).__name__}: {str(e)[:200]} (kept existing)')
    else:
        status.append('x: skipped this run (no X_API_KEY secret or not an X day), kept existing')

    now = datetime.now(IST)
    changed = json.dumps({k: v for k, v in feed.items() if k not in ('updated', 'checked')}, sort_keys=True) != \
        json.dumps({k: v for k, v in json.loads(before).items() if k not in ('updated', 'checked')}, sort_keys=True)
    if changed:
        feed['updated'] = now.date().isoformat()
    if changed or now.weekday() == 0 or feed.get('checked', '')[:10] < (now - timedelta(days=7)).date().isoformat():
        feed['checked'] = now.isoformat(timespec='minutes')
    feed['note'] = ('Read by www.murwdf.org/connect. Refreshed automatically by GitHub Actions '
                    '(.github/workflows/refresh.yml). Newest first.')
    after = json.dumps(feed, sort_keys=True)
    if after != before:
        with open(FEED, 'w', encoding='utf-8') as f:
            json.dump(feed, f, indent=2, ensure_ascii=False)
            f.write('\n')
    print('\n'.join(status))
    print('posts.json', 'updated' if after != before else 'unchanged')
    # fail the run (so GitHub emails the owner) only if a configured source errored
    if any('ERROR' in s for s in status):
        sys.exit(1)


if __name__ == '__main__':
    main()
