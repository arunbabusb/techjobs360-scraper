# 🔐 GitHub Secrets Setup Guide

## REQUIRED SECRETS (Set these NOW):

Go to: https://github.com/arunbabusb/techjobs360-scraper/settings/secrets/actions

### 1. WP_URL
```
Value: https://techjobs360.com
```
❗ MUST start with https:// or scraper will fail silently!

### 2. WP_USERNAME
```
Value: your-wordpress-admin-username
```

### 3. WP_APP_PASSWORD
```
Value: xxxx xxxx xxxx xxxx (with spaces)
```

**How to get Application Password:**
1. WordPress admin → Users → Your Profile
2. Scroll to "Application Passwords"
3. Name: "TechJobs360 Scraper"
4. Click "Add New"
5. COPY the password (format: xxxx xxxx xxxx xxxx)

## FIXING FSPOSTER LINKEDIN & TELEGRAM TEMPLATES

### Why your posts showed raw `title` / `excerpt` / `custom_field_…` text

Two things make FSPoster print a tag name as literal text instead of real content:

1. **Wrong tag names.** FSPoster does **not** recognise `{title}` or `{excerpt}`.
   Its real post tags are `{post_title}`, `{post_excerpt}`, `{post_content}`,
   `{post_url}` and `{short_link}`. An unknown tag such as `{title}` is printed
   as-is — FSPoster even drops the braces, so it comes out as bare `title`.
   (That earlier `{title}` / `{excerpt}` template was wrong — this is the fix.)
2. **Hand-typed custom fields.** `{custom_field_…}` tags can't be typed in by hand.
   In FSPoster you click the **Custom Field** keyword button, then the small
   **settings (⚙) icon**, and enter the meta key (e.g. `fsp_employer`). Typing
   `{custom_field_fsp_employer}` yourself prints it literally — exactly what the
   broken LinkedIn post showed.

> 👉 **Golden rule:** build the template with FSPoster's **keyword buttons** above
> the editor — don't hand-type tags. The button inserts the exact token your
> FSPoster version expects, so it can never come out as raw text again.

### Step 1 — (Optional) Install the bridge plugin

Upload **`fsposter-wjm-bridge.php`** to `/wp-content/plugins/` and activate it in
WordPress Admin → Plugins. It guarantees every job has a **clean plain-text excerpt**
(no `<style>` CSS or JSON-LD) and exposes `fsp_employer` / `fsp_location` for
FSPoster's Custom Field keyword. **The recommended template below works without it.**

### Step 2 — Bulk-sync existing jobs

Go to **WordPress Admin → Settings → FSPoster WJM Bridge** and click **"Sync All Jobs Now"**
to clean up the excerpt of every previously published listing in one click.

### Step 3 — Rebuild the template in FSPoster (using the keyword buttons)

Go to **FSPoster → Accounts**, open your LinkedIn / Telegram account, and rebuild the
post template using the layouts below. Insert each tag with its **keyword button**, not
by hand-typing.

---

#### LinkedIn Template — recommended (no setup, never breaks)

Uses only core post tags, so it always renders real content:

```
🚀 We're hiring: {post_title}

{post_excerpt}

✅ Apply now → {short_link}

#TechJobs #Hiring #RemoteWork #CareerOpportunities
```

Insert each tag with its keyword button — **Post Title** → `{post_title}`,
**Post Excerpt** → `{post_excerpt}`, **Short URL** → `{short_link}`. It renders like:

```
🚀 We're hiring: Senior Java Developer

Join a fast-growing fintech team building low-latency payment platforms in Java
and Spring Boot. Own services end to end, mentor engineers, and ship every week.

✅ Apply now → https://techjobs360.com/job/senior-java-developer

#TechJobs #Hiring #RemoteWork #CareerOpportunities
```

#### LinkedIn Template — enhanced (adds company + location)

Use this **only** if the bridge plugin is installed **and** you add the two custom
fields with the **Custom Field** keyword button (⚙ settings icon → type `fsp_employer`,
then add a second one for `fsp_location`). Do **not** hand-type these two tags:

```
🚀 We're hiring: {post_title}

🏢 {custom_field_fsp_employer}   📍 {custom_field_fsp_location}

{post_excerpt}

✅ Apply now → {short_link}

#TechJobs #Hiring #RemoteWork #CareerOpportunities
```

---

#### Telegram Template

Enable **Markdown** parse mode in FSPoster's Telegram account settings, then build:

```
🚀 *{post_title}*

{post_excerpt}

🔗 [Apply now]({post_url})

#TechJobs #Hiring
```

---

## OPTIONAL: Channel Poster Secrets (WordPress Plugin)

The **TechJobs360 Channel Poster** plugin (`techjobs360-channel-poster.php`) sends notifications
to messaging channels when a new job is published. All settings are configured directly in
**WordPress Admin → Settings → TJ360 Channels** — no GitHub secrets needed.

Credentials you will enter in the WordPress admin:

| Channel   | What you need |
|-----------|--------------|
| Telegram  | Bot token from @BotFather + Channel ID or @username |
| WhatsApp  | Twilio Account SID, Auth Token, From/To numbers |
| Slack     | Incoming Webhook URL (api.slack.com/messaging/webhooks) |
| Discord   | Webhook URL (Channel Settings → Integrations → Webhooks) |

**Installation:**
1. Upload `techjobs360-channel-poster.php` to `/wp-content/plugins/` on your server.
2. In WordPress admin → Plugins, activate **TechJobs360 Channel Poster**.
3. Go to **Settings → TJ360 Channels** and fill in your credentials.
4. Click **Save Channel Settings**.
5. Use **Send Test Notification** to verify everything works.

---

## TRIGGER MANUAL RUN NOW:

1. Go to: https://github.com/arunbabusb/techjobs360-scraper/actions
2. Click "TechJobs360 FREE Scraper"
3. Click "Run workflow" (top right)
4. Click green "Run workflow" button

Jobs will post in 5-10 minutes!
