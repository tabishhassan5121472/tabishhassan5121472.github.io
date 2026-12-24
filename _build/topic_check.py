#!/usr/bin/env python3
"""Will this topic get views? A free, rough check before writing an article.

    python3 _build/topic_check.py "claude code vs cursor" ["other topic" ...] [--tag ai]

Uses only free public endpoints, and sends only the topic words:
  1. Google autocomplete: do people search this, and which phrasings? (search demand)
  2. Hacker News (Algolia API): how did similar stories do in the last 12 months? (share demand)
  3. dev.to API: how many articles already exist for the tag, and how they did. (competition, reach)
  4. Wikipedia pageviews API: how many people read about the subject each month. (size of the audience)
Prints a 0-10 score per signal, a total, a REACH tier, and the best search phrasings to use in the
title, H2s and FAQ.

REACH tier (Tabish, 24 Dec 2026: target articles that can reach 500k to 1M views):
  A = the subject has a mass audience and similar stories have gone very big. 500k+ views is possible.
  B = a large audience. 50k to 500k is possible.
  C = a niche subject. Even a perfect article stays under about 50k. Do not pick these.
The tier is a ceiling, not a forecast: it says how many people could care, not how many will come.
Reaching the ceiling still needs the article to rank or to be shared.
    python3 _build/topic_check.py --rank "topic one" "topic two" ...   prints a table, best reach first It is a guide, not a promise: a strong test with a clear chart can still win
on a weak topic, and a weak article will lose on a strong one.
"""
import json, statistics, sys, time, urllib.error, urllib.parse, urllib.request

UA = {"User-Agent": "topic-check/1.1 (blog topic research for tabishapps.com)"}


def get(url, tries=4):
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code != 429 or n == tries - 1:
                raise
            time.sleep(4 * (n + 1))  # rate limited: wait and try again


def autocomplete(q):
    data = get("https://suggestqueries.google.com/complete/search?client=firefox&hl=en&q=" + urllib.parse.quote(q))
    return data[1] if len(data) > 1 else []


def search_signal(topic):
    phrasings = set()
    exact = 0
    for prefix in ["", "how to ", "best ", "why "]:
        s = autocomplete(prefix + topic)
        phrasings.update(s)
        exact += sum(1 for x in s if topic.lower() in x.lower())
        time.sleep(0.3)
    for suffix in [" vs", " cost", " 2026", " tutorial"]:
        s = autocomplete(topic + suffix)
        phrasings.update(s)
        time.sleep(0.3)
    words = [w for w in topic.lower().split() if len(w) > 2]
    on_topic = sorted((x for x in phrasings if all(w in x.lower() for w in words)), key=len)
    # Google only suggests phrasings that real people type often, so many on-topic
    # suggestions = real search demand.
    score = min(10, round(len(on_topic) / 2))
    return score, on_topic[:15]


def hn_signal(topic):
    since = int(time.time()) - 365 * 86400
    url = ("https://hn.algolia.com/api/v1/search?tags=story&hitsPerPage=50&restrictSearchableAttributes=title&typoTolerance=false&advancedSyntax=true&numericFilters=created_at_i>%d&query=%s"
           % (since, urllib.parse.quote(" ".join('"%s"' % w for w in topic.split()))))
    hits = get(url).get("hits", [])
    pts = sorted((h.get("points") or 0 for h in hits), reverse=True)
    top = [(h.get("points") or 0, h.get("title")) for h in sorted(hits, key=lambda h: -(h.get("points") or 0))[:5]]
    if not pts:
        return 0, 0, 0, top
    med = statistics.median(pts)
    big = sum(1 for p in pts if p >= 100)
    score = min(10, round(big * 1.5 + min(4, med / 25)))
    return score, len(pts), big, top


def devto_signal(topic, tag=None):
    tag = tag or "".join(ch for ch in topic.lower().split()[0] if ch.isalnum())
    arts = get(f"https://dev.to/api/articles?per_page=30&top=365&tag={urllib.parse.quote(tag)}")
    if not arts:
        return 0, tag, 0
    reacts = [a.get("public_reactions_count", 0) for a in arts]
    med = statistics.median(reacts)
    return min(10, round(med / 10)), tag, med


def wiki_signal(topic):
    """Monthly readers of the closest English Wikipedia article: a free, official proxy for audience size.
    Tries the full topic, then shorter forms, and reports which article it used."""
    words = [w for w in topic.split() if w.lower() not in ("vs", "versus", "how", "to", "why", "best", "the", "a", "is", "does", "what")]
    tries = [" ".join(words)] + [" ".join(words[:n]) for n in (2, 1) if len(words) > n]
    best = (0, "-")
    key = [w.lower() for w in words if len(w) > 2]
    # the four last complete months
    first = time.gmtime(time.time())
    end = time.strftime("%Y%m01", first)
    start = time.strftime("%Y%m01", time.gmtime(time.time() - 135 * 86400))
    for t in tries:
        try:
            hits = get("https://en.wikipedia.org/w/api.php?action=query&list=search&srlimit=3&format=json&srsearch=" + urllib.parse.quote(t))["query"]["search"]
            # only an article whose title shares a word with the topic counts; a loose match would inflate the number
            title = next((h["title"] for h in hits if any(k in h["title"].lower().replace("-", "") for k in key)), None)
            if not title:
                continue
            items = get("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/%s/monthly/%s/%s"
                        % (urllib.parse.quote(title.replace(" ", "_"), safe=""), start, end)).get("items", [])
            months = [i["views"] for i in items if i["timestamp"][:6] != time.strftime("%Y%m", first)]
            if months:
                monthly = round(statistics.median(months))  # median, so one spike month does not decide
                if monthly > best[0]:
                    best = (monthly, title)
        except Exception as e:
            print(f"  (audience lookup failed for '{t}': {str(e)[:60]})")
        time.sleep(1.2)
    return best


def reach(s_score, hn_top, wiki_monthly):
    """A/B/C ceiling. Thresholds are rough and deliberately strict for A."""
    hn_best = hn_top[0][0] if hn_top else 0
    if wiki_monthly >= 150_000 and (hn_best >= 500 or s_score >= 8):
        return "A", "500k+ possible"
    if wiki_monthly >= 30_000 and (hn_best >= 150 or s_score >= 6):
        return "B", "50k to 500k possible"
    return "C", "under about 50k: pick another topic"


if __name__ == "__main__":
    args = sys.argv[1:] or ["claude code vs cursor"]
    tag = None
    if "--tag" in args:
        i = args.index("--tag"); tag = args[i + 1]; del args[i:i + 2]
    rank = "--rank" in args
    args = [a for a in args if a != "--rank"]
    table = []
    for t in args:
        try:
            s_score, phr = search_signal(t)
        except Exception as e:
            s_score, phr = 0, []
            print(f"  (Google phrasings failed for '{t}': {str(e)[:60]})")
        try:
            h_score, n, big, top = hn_signal(t)
        except Exception as e:
            h_score, n, big, top = 0, 0, 0, []
            print(f"  (Hacker News lookup failed for '{t}': {str(e)[:60]})")
        try:
            d_score, used, med = devto_signal(t, tag)
        except Exception:
            d_score, used, med = 0, "-", 0
        total = round(s_score * 0.45 + h_score * 0.35 + d_score * 0.2, 1)
        verdict = "GO" if total >= 5 else ("MAYBE: needs a strong original result" if total >= 3 else "SKIP or rephrase")
        print(f"\n=== {t} ===")
        print(f"Search demand  {s_score}/10  ({len(phr)} Google phrasings)")
        print(f"Share demand   {h_score}/10  (HN, 12 months: {n} stories, {big} with 100+ points)")
        print(f"Dev.to reach   {d_score}/10  (tag '{used}', median {med} reactions on top posts)")
        w_monthly, w_title = wiki_signal(t)
        tier, tier_note = reach(s_score, top, w_monthly)
        table.append((tier, -w_monthly, -total, t, w_title))
        print(f"Audience size  {w_monthly:,} readers a month of the Wikipedia article '{w_title}'")
        print(f"TOTAL {total}/10 -> {verdict}")
        print(f"REACH {tier} -> {tier_note}")
        print("Use these phrasings in the title, H2s and FAQ:")
        for p in phr:
            print("  -", p)
        if top:
            print("Best similar HN stories (study their angle):")
            for p, title in top:
                print(f"  {p:>5}  {title}")
    if rank:
        print("\n=== Ranked, best reach first (write only A, or B if no A; never C) ===")
        for tier, w, tot, t, title in sorted(table):
            print(f"  {tier}  {-w:>10,} /month  total {-tot:>4}  {t}   [{title}]")
