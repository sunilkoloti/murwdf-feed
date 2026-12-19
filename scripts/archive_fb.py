"""One-off: archive the Facebook page's posts (text, dates, links) and download
photos for posts that match the topics we want on the Campaigns timeline.
Writes archive/posts.json and archive/img/<post_id>_<n>.jpg. Stdlib only."""
import json, os, re, sys, urllib.request, urllib.parse

TOKEN = os.environ.get("FB_PAGE_TOKEN")
if not TOKEN:
    sys.exit("FB_PAGE_TOKEN missing")
FIELDS = "id,message,created_time,permalink_url,full_picture,attachments{media,subattachments.limit(12){media}}"
TOPICS = {
    "vatika": r"sind(h|o)o?r|vatika|hilltop|hill top",
    "dp-hearing": r"dp hearing|green zone|हरित",
    "tree-plantation": r"anandvan|tree plantation|वृक्षारोपण|handewadi",
    "pmc-cognizance": r"cognizance|took cognisance",
    "sewerage": r"sewer|windchimes|drainage line|मलनिस्सारण वाहिनी",
    "commissioner-visit": r"आयुक्त|commissioner",
    "gpp": r"garbage processing|\\bGPP\\b|कचरा प्रक्रिया",
    "encroachment": r"encroach|demolition|JCB|अतिक्रमण",
    "ewaste": r"e-waste|ewaste|plastic waste",
    "kids-event": r"explore, create|creative club",
}

def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)

url = "https://graph.facebook.com/v21.0/me/posts?" + urllib.parse.urlencode(
    {"fields": FIELDS, "limit": 50, "access_token": TOKEN})
posts = []
while url and len(posts) < 600:
    d = get(url)
    posts += d.get("data", [])
    url = d.get("paging", {}).get("next")
print("posts fetched:", len(posts))

os.makedirs("archive/img", exist_ok=True)
out = []
for p in posts:
    msg = p.get("message") or ""
    imgs = []
    for a in (p.get("attachments") or {}).get("data", []):
        subs = (a.get("subattachments") or {}).get("data", [])
        for s in (subs or [a]):
            src = ((s.get("media") or {}).get("image") or {}).get("src")
            if src and src not in imgs:
                imgs.append(src)
    if not imgs and p.get("full_picture"):
        imgs.append(p["full_picture"])
    topics = [k for k, rx in TOPICS.items() if re.search(rx, msg, re.I)]
    saved = []
    if topics:
        for i, src in enumerate(imgs[:10]):
            fn = f"archive/img/{p['id'].replace('_', '-')}_{i+1}.jpg"
            try:
                urllib.request.urlretrieve(src, fn)
                saved.append(fn)
            except Exception as e:
                print("img fail", p["id"], e)
    out.append({"id": p["id"], "date": p.get("created_time"), "url": p.get("permalink_url"),
                "message": msg, "image_count": len(imgs), "topics": topics, "images": saved})
json.dump(out, open("archive/posts.json", "w"), ensure_ascii=False, indent=1)
print("matched:", sum(1 for o in out if o["topics"]), "images saved:", sum(len(o["images"]) for o in out))
