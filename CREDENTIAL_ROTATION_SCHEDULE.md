# Credential Rotation Schedule & Compliance Documentation

**Purpose:** Maintain security by regularly rotating all API keys, tokens, and passwords  
**Created:** August 29, 2026  
**Last Updated:** August 29, 2026  

---

## 🔐 Credential Inventory

### Tier 1: Critical (Rotate Every 90 Days)

| Credential | Storage | Rotation Due | Last Rotated | Owner |
|-----------|---------|-----------|--------------|-------|
| WordPress App Password | GitHub Secrets: `TECHJOBS_WP_APP_PASSWORD` | Oct 29, 2026 | Aug 29, 2026 | Admin |
| Apify Token | GitHub Secrets: `APIFY_TOKEN` | Oct 29, 2026 | Aug 29, 2026 | DevOps |
| AdSense Publisher ID | WordPress Options | Dec 29, 2026 | Aug 29, 2026 | Monetization |

### Tier 2: Important (Rotate Every 180 Days)

| Credential | Storage | Rotation Due | Last Rotated | Owner |
|-----------|---------|-----------|--------------|-------|
| Google Search Console API Key | WordPress Options | Feb 28, 2027 | Aug 29, 2026 | SEO |
| Telegram Bot Token | GitHub Secrets: `TELEGRAM_BOT_TOKEN` | Feb 28, 2027 | Aug 29, 2026 | Alerts |
| IndexNow Key | GitHub Secrets: `INDEXNOW_KEY` | Feb 28, 2027 | Aug 29, 2026 | SEO |

### Tier 3: Maintenance (Rotate Annually)

| Credential | Storage | Rotation Due | Last Rotated | Owner |
|-----------|---------|-----------|--------------|-------|
| WordPress Database Backup Key | Not documented | Aug 29, 2027 | N/A | DevOps |
| Backup Storage API Key | Not documented | Aug 29, 2027 | N/A | DevOps |
| Monitoring/Alert Keys | Not documented | Aug 29, 2027 | N/A | DevOps |

---

## 📅 Rotation Calendar

### Month 1: August 29, 2026 ✅
- [x] Initial setup of all credentials
- [x] WordPress app password created
- [x] Apify token obtained
- [x] GitHub secrets configured

### Month 4: November 29, 2026 (Due)
- [ ] **90-Day Rotation - WordPress App Password**
  - Steps below in "How to Rotate Credentials"
  - Email: Set calendar reminder
  - Approval: None required (self-service)

### Month 4: November 29, 2026 (Due)
- [ ] **90-Day Rotation - Apify Token**
  - Go to https://console.apify.com/account/integrations
  - Regenerate API token
  - Update GitHub Secret: `APIFY_TOKEN`
  - Test with next scheduled workflow run

### Month 6: February 28, 2027 (Due)
- [ ] **180-Day Rotation - Telegram Bot Token**
  - Go to Telegram BotFather (@BotFather)
  - Command: `/revoke` then `/token`
  - Update GitHub Secret: `TELEGRAM_BOT_TOKEN`
  - Verify alerts working

### Month 6: February 28, 2027 (Due)
- [ ] **180-Day Rotation - IndexNow Key**
  - Go to https://www.bing.com/indexnow
  - Regenerate API key
  - Update GitHub Secret: `INDEXNOW_KEY`
  - Submit test URL to verify

### Month 12: August 29, 2027 (Due)
- [ ] **Annual Security Audit**
  - Review all GitHub secrets
  - Audit WordPress admin users
  - Check database backup integrity
  - Review server access logs
  - Update this document

---

## 🔄 How to Rotate Credentials

### WordPress App Password (90 days)

1. **In WordPress Admin:**
   - Go to Users → Your Profile
   - Scroll to "Application Passwords"
   - Find "GitHub Actions" entry
   - Click "Delete"

2. **Create New Password:**
   - Click "Add new application password"
   - Name: "GitHub Actions"
   - Click "Generate Password"
   - Copy the new password (looks like: `xxxx xxxx xxxx xxxx xxxx`)

3. **Update GitHub Secret:**
   - Go to https://github.com/arunbabusb/techjobs360-scraper/settings/secrets/actions
   - Find `TECHJOBS_WP_APP_PASSWORD`
   - Click edit (pencil icon)
   - Replace with new password
   - Click "Update secret"

4. **Verify:**
   - Run workflow: https://github.com/arunbabusb/techjobs360-scraper/actions
   - Choose "TechJobs360 — Daily Job Scraper & Publisher"
   - Click "Run workflow" (keep inputs default)
   - Wait for success

5. **Log Rotation:**
   - Update this document "Last Rotated" date
   - Add note if any issues occurred

---

### Apify Token (90 days)

1. **Go to Apify Console:**
   - https://console.apify.com/account/integrations

2. **Regenerate Token:**
   - Find your API token section
   - Click "Regenerate"
   - Confirm the prompt

3. **Copy New Token:**
   - Select and copy the new token
   - Keep it secure (show to no one)

4. **Update GitHub Secret:**
   - https://github.com/arunbabusb/techjobs360-scraper/settings/secrets/actions
   - Edit `APIFY_TOKEN`
   - Paste new token
   - Click "Update secret"

5. **Test the Integration:**
   - Trigger workflow with `--with-apify` flag
   - Verify jobs are scraped successfully

---

### Telegram Bot Token (180 days)

1. **Open Telegram:**
   - Search for "@BotFather" in Telegram
   - Send `/revoke` command
   - Select your TechJobs360 bot

2. **Get New Token:**
   - Send `/token` to BotFather
   - Select your bot
   - Copy the new token

3. **Update GitHub Secret:**
   - Edit `TELEGRAM_BOT_TOKEN` in GitHub
   - Paste new token

4. **Test Notifications:**
   - Trigger a workflow run manually
   - Verify alert message arrives in Telegram chat

---

## ✋ Escalation Procedures

### If Password Compromise Suspected:
1. **Immediately rotate the credential** (don't wait for schedule)
2. **Review access logs:**
   - WordPress admin log (install WP Activity Log plugin)
   - GitHub Actions workflow runs
   - WordPress REST API access logs
3. **Force logout all sessions:**
   - WordPress: Users → Sessions → Log Out Everywhere
   - GitHub: Settings → Sessions → Revoke all
4. **Document incident:**
   - Create GitHub issue: "SECURITY: Suspected credential compromise"
   - Tag with `security` label
   - Record date and remediation steps

### If Workflow Fails After Rotation:
1. **Check error message:**
   - GitHub Actions: https://github.com/arunbabusb/techjobs360-scraper/actions
   - Most common: Typo in secret value

2. **Verify Secret Value:**
   - Go to GitHub Secrets
   - Copy the value again carefully
   - Check for extra spaces before/after
   - Test locally if possible: `echo $TECHJOBS_WP_APP_PASSWORD`

3. **Rollback (if urgent):**
   - Rotate back to previous credential temporarily
   - Update GitHub secret with old value
   - Re-run workflow
   - Schedule fixing rotation for next scheduled window

---

## 📊 Compliance Checklist

### Monthly (First of Month)
- [ ] Review access logs in WordPress
- [ ] Check GitHub security alerts
- [ ] Verify no unauthorized users in WordPress
- [ ] Confirm latest backups exist

### Quarterly (Every 90 Days)
- [ ] Rotate Tier 1 credentials per schedule above
- [ ] Review credential usage patterns
- [ ] Audit AWS/hosting account
- [ ] Update this document with new rotation dates

### Annually (August 29)
- [ ] Full security audit (Tier 3 rotation)
- [ ] Review all GitHub secrets for unused keys
- [ ] Audit WordPress plugins for security updates
- [ ] Update this document for next year

---

## 🛡️ Security Best Practices

### DO ✅
- ✅ Store credentials in GitHub Secrets (encrypted at rest)
- ✅ Use environment variables to access credentials
- ✅ Rotate on schedule (don't skip)
- ✅ Document each rotation
- ✅ Use unique, strong passwords for each service
- ✅ Enable 2FA on all accounts (WordPress, GitHub, Google, etc.)
- ✅ Review access logs regularly
- ✅ Immediately rotate if compromise suspected

### DON'T ❌
- ❌ Hardcode credentials in code/config files
- ❌ Share credentials via email, Slack, or unencrypted channels
- ❌ Use same password for multiple services
- ❌ Skip rotation schedule
- ❌ Store credentials in browser favorites/autocomplete
- ❌ Copy/paste into terminal history without care
- ❌ Leave admin sessions open unattended
- ❌ Ignore security alerts

---

## 📞 Contact & Escalation

**Security Coordinator:** [Your name/email]  
**WordPress Admin:** [Admin name/email]  
**DevOps Lead:** [DevOps name/email]  

**Report Security Issue:**
- Create private GitHub security advisory
- Or email: [security contact email]
- Include: what, when, how discovered, immediate action taken

---

## 📝 Version History

| Version | Date | Changes | Author |
|---------|------|---------|--------|
| 1.0 | Aug 29, 2026 | Initial schedule created | Claude |
| — | — | — | — |

---

## 🔍 Verification Checklist

After each rotation, verify with this checklist:

- [ ] New credential value copied correctly (no extra spaces)
- [ ] GitHub Secret updated successfully
- [ ] Workflow test passed (if applicable)
- [ ] No broken functionality reported
- [ ] Old credential still works (for rollback if needed)
- [ ] This document updated with new rotation date
- [ ] Team notified of credential rotation
- [ ] Calendar reminder set for next rotation

---

**Status:** ✅ Initial schedule established  
**Next Review:** November 29, 2026 (90-day check-in)  
**Next Rotation:** November 29, 2026 (WordPress App Password + Apify Token)
