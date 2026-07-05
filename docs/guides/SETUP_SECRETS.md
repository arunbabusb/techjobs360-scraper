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

### Why posts show raw `{custom_field_...}` text

WP Job Manager saves company name, location, etc. with a **leading underscore** (e.g. `_company_name`).
WordPress treats underscore-prefixed keys as "hidden", so FSPoster's `{custom_field_*}` tags
**cannot read them** — they just print the placeholder literally.

### Step 1 — Install the bridge plugin

Upload **`fsposter-wjm-bridge.php`** to `/wp-content/plugins/` and activate it in
WordPress Admin → Plugins. This plugin automatically copies the hidden fields to
public aliases every time a job is saved or published.

### Step 2 — Bulk-sync existing jobs

Go to **WordPress Admin → Settings → FSPoster WJM Bridge** and click **"Sync All Jobs Now"**
to populate the aliases for all previously published listings.

### Step 3 — Paste these templates into FSPoster

Go to **FSPoster → Accounts** and open your LinkedIn and Telegram accounts.
Replace the post template with the text below.

---

#### LinkedIn Template (copy exactly)

```
🚀 We're hiring: {title}

{custom_field_fsp_employer} is looking for a talented {title} to join their team in {custom_field_fsp_location}.

📋 About the role:
{excerpt}

✅ Apply here → {short_link}

#TechJobs #Hiring #RemoteWork #CareerOpportunities
```

> **Why this works:** only uses `{title}`, `{excerpt}`, `{short_link}` (always populated by FSPoster)
> and the two bridge aliases `fsp_employer` / `fsp_location` (populated by the plugin above).
> No salary/requirement fields that don't exist — no more raw placeholder text.

---

#### Telegram Template (copy exactly)

Enable **Markdown** parse mode in FSPoster's Telegram account settings, then use:

```
🚀 *{title}*

🏢 *Company:* {custom_field_fsp_employer}
📍 *Location:* {custom_field_fsp_location}

{excerpt}

🔗 [Apply now]({short_link})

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
