# FS Poster Templates — TechJobs360 (all channels)

Copy-ready post templates for every FS Poster channel. They use **only core post
tags**, which FS Poster always fills straight from the WordPress post — so a post
can never print raw `{tag}` text again.

## The 5 rules that keep these working

1. **Build templates with FS Poster's keyword buttons** (the chips above the editor).
   Don't hand-type tags — the button inserts the exact token your FS Poster version
   expects.
2. **Only these tags are safe on every network:**
   `{post_title}` · `{post_excerpt}` · `{post_url}` · `{short_link}`
3. **Never hand-type `{custom_field_…}`.** FS Poster won't recognise it and prints it
   literally. To add company/location, click the **Custom Field** keyword button →
   ⚙ settings icon → enter `fsp_employer` (and again for `fsp_location`). Requires the
   `fsposter-wjm-bridge.php` plugin active + "Sync All Jobs Now".
4. **Where to set them:** FS Poster → **Accounts** → open each account → **Customize /
   Post Template**. To cover everything at once, set a **global default** in FS Poster →
   **Settings → Customize Sharing**; per-account templates override the global.
5. **`{post_excerpt}` is kept clean** (no CSS/JSON) by the bridge plugin — that's why we
   use it for the body instead of `{post_content}`.

---

## Universal template (safe on every text network)

Use this everywhere if you want one template to rule them all — this is the
TechJobs360 house style:

```
🚀 New jobs: {post_title}

{post_excerpt}

✅ Apply now → {post_url}

#TechJobs #Hiring #RemoteWork

#TechJobs360 #TechHiring #IndiaJobs #RemoteJobs {tags}
```

`{tags}` turns the post's tags into `#hashtags` automatically — **insert it with FS
Poster's Tags (or Categories) keyword button, don't hand-type it**, and don't put a `#`
in front (FS Poster adds it). See "Hashtags & dynamic tags" below.

### Hashtags & dynamic tags

- **Static hashtags** (`#TechJobs360`, `#IndiaJobs`, …) are plain text — add as many as
  you like; they always work.
- **Dynamic hashtags from categories/tags:** do **not** hand-type `#{categories}` —
  that isn't an FS Poster tag and prints literally (the exact bug we just fixed). Click
  FS Poster's **Tags** / **Categories** keyword button instead; it outputs each term
  already formatted as a `#hashtag`, so no leading `#` is needed.
- **Test on one post first.** TechJobs360 listings are `job_listing` posts using
  WP Job Manager taxonomies (job type / region), so the terms keyword may output
  something like `#FullTime #Remote` — or nothing if those taxonomies aren't mapped to
  FS Poster. If it comes out empty, just keep the static hashtags.

The per-channel versions below are tuned for each platform's limits and conventions —
swap their first line for `🚀 New jobs:` and append the branded hashtag block to keep
them all consistent.

---

## LinkedIn

```
🚀 We're hiring: {post_title}

{post_excerpt}

✅ Apply now → {short_link}

#TechJobs #Hiring #RemoteWork #CareerOpportunities
```

## Facebook

```
🚀 New job alert: {post_title}

{post_excerpt}

👉 Apply here: {post_url}

#TechJobs #Hiring #RemoteJobs #NowHiring
```

> Use `{post_url}` (full link) so Facebook builds a link-preview card. Keep to a few hashtags.

## X / Twitter

280-character limit — keep it lean (links count as 23 chars):

```
🚀 Hiring: {post_title}

Apply → {short_link}

#TechJobs #Hiring #RemoteWork
```

> If your titles are short you can add `{post_excerpt}` back in, but X will truncate past 280.

## Telegram

Enable **Markdown** parse mode in the account settings, then:

```
🚀 *{post_title}*

{post_excerpt}

🔗 [Apply now]({post_url})

#TechJobs #Hiring
```

## Instagram

Needs a **featured image** on the job, and links are **not clickable** in captions:

```
🚀 We're hiring: {post_title}

{post_excerpt}

🔗 Apply via the link in our bio — search this role on techjobs360.com

.
.
#TechJobs #Hiring #RemoteWork #TechCareers #JobSearch #NowHiring #DeveloperJobs #ITJobs #CareerGrowth #JobOpening #WeAreHiring #TechCommunity
```

## Threads / Mastodon / Bluesky

Short networks with clickable links (Bluesky ~300, Mastodon ~500, Threads ~500):

```
🚀 We're hiring: {post_title}

{post_excerpt}

Apply → {post_url}

#TechJobs #Hiring #RemoteWork
```

## Pinterest

Needs a **featured image**; this fills the Pin description:

```
🚀 Hiring: {post_title}

{post_excerpt}

Apply: {post_url}

#TechJobs #Hiring #RemoteWork #TechCareers #JobSearch
```

## Reddit

Reddit has a **title** and a **body**, and **hashtags don't work** — leave them out and
follow each subreddit's self-promotion rules.

**Title:**
```
[Hiring] {post_title}
```
**Body (selftext):**
```
{post_excerpt}

Full details & apply: {post_url}
```

## Discord

Markdown supported; `<…>` around the URL suppresses the embed if you don't want one:

```
🚀 **We're hiring: {post_title}**

{post_excerpt}

🔗 [Apply now]({post_url})
```

## Google Business Profile

One short paragraph, no hashtags:

```
We're hiring: {post_title}. {post_excerpt} Apply here: {post_url}
```

---

## Optional: add company + location (any network)

After installing `fsposter-wjm-bridge.php` and running "Sync All Jobs Now", insert the
two custom fields with the **Custom Field** keyword button (⚙ → `fsp_employer`, then
`fsp_location`). Example LinkedIn layout:

```
🚀 We're hiring: {post_title}

🏢 {custom_field_fsp_employer}   📍 {custom_field_fsp_location}

{post_excerpt}

✅ Apply now → {short_link}

#TechJobs #Hiring #RemoteWork #CareerOpportunities
```

Do **not** hand-type the two `{custom_field_…}` tags — add them with the keyword button.
