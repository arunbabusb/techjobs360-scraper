# FS Poster Templates — TechJobs360 (all channels)

One **universal post template** for every FS Poster channel (LinkedIn, Telegram,
Facebook, X, …). It uses **only core post tags**, which FS Poster always fills straight
from the WordPress post — so no channel can ever print raw `{tag}` text again.

## The 5 rules that keep this working

1. **Build the template with FS Poster's keyword buttons** (the chips above the editor).
   Don't hand-type tags — the button inserts the exact token your FS Poster version
   expects.
2. **Only these tags are safe on every network:**
   `{post_title}` · `{post_excerpt}` · `{post_url}` · `{short_link}`
3. **Never hand-type `{custom_field_…}`.** FS Poster won't recognise it and prints it
   literally. To add company/location, click the **Custom Field** keyword button →
   ⚙ settings icon → enter `fsp_employer` (and again for `fsp_location`). Requires the
   `fsposter-wjm-bridge.php` plugin active + "Sync All Jobs Now".
4. **Set it once, globally:** paste the template into FS Poster → **Settings → Customize
   Sharing** (the global default), then **clear any old per-account templates** so every
   channel inherits it — a per-account template overrides the global one, and those old
   per-account templates are exactly what printed the raw `{title}` / `{excerpt}` text.
5. **`{post_excerpt}` is kept clean** (no CSS/JSON) by the bridge plugin — that's why we
   use it for the body instead of `{post_content}`.

---

## The universal template (use on every channel)

This is the TechJobs360 house style:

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

---

## Apply it to every channel

1. **Set the global default:** FS Poster → **Settings → Customize Sharing** → build the
   universal template with the keyword buttons.
2. **Clear the old per-account templates** on LinkedIn, Telegram, Facebook, etc. With
   them gone, every channel inherits the global default automatically.
3. If your FS Poster version has no global-default box, paste the same template into each
   account's **Customize / Post Template** instead.

## Per-platform notes (same template — just be aware)

| Network | Heads-up |
|---|---|
| LinkedIn / Facebook | Works as-is. `{post_url}` builds a link-preview card. |
| **X / Twitter** | 280-char limit, so the full template will often be **truncated**. If you post to X, use a trimmed copy: `🚀 New jobs: {post_title}` + `Apply → {short_link}` + one hashtag line. |
| **Telegram** | Keep parse mode on **plain text** (not Markdown) — Markdown mode breaks if a title/excerpt contains `_ * [ ]`. |
| **Instagram / Pinterest** | Need a **featured image** on the job or FS Poster won't post. On Instagram the link is **not clickable** in the caption (followers see the URL as text; "link in bio" still works). |
| **Reddit** | Hashtags read as spam and the link belongs in the body, not the title. Fine to post, but a no-hashtag variant performs better. |
| Threads / Mastodon / Bluesky / Discord / Google Business | Work as-is; links are clickable. |

---

## Optional: add company + location (any network)

After installing `fsposter-wjm-bridge.php` and running "Sync All Jobs Now", insert the
two custom fields with the **Custom Field** keyword button (⚙ → `fsp_employer`, then
`fsp_location`):

```
🚀 New jobs: {post_title}

🏢 {custom_field_fsp_employer}   📍 {custom_field_fsp_location}

{post_excerpt}

✅ Apply now → {post_url}

#TechJobs #Hiring #RemoteWork

#TechJobs360 #TechHiring #IndiaJobs #RemoteJobs {tags}
```

Do **not** hand-type the two `{custom_field_…}` tags — add them with the keyword button.
