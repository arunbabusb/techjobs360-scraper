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
