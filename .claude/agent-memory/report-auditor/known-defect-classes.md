---
name: known-defect-classes
description: Classes of problems found in Play Store Pulse emails and reports, checked first on every audit
type: project
---

1. **Quote from the wrong theme.** A user quote from one complaint theme is used to support a claim about another. Seen 20-12-2026: the delivery team email quoted a food quality review ("cold food ... coupling my order") in a paragraph about late delivery. The checker now blocks it when `themes` is declared; still read the sentence around every quote.
2. **Relative deadline in a quiet week.** "By the end of next week" written on 20-12-2026 landed on 25-12-2026. The checker now blocks deadlines inside `config/calendar.json` quiet periods; also check fixed dates make sense for the team.
3. **Duplicate drafts.** A newer version of a team email was saved while the older draft for the same team stayed in Gmail (19-12 and 20-12-2026). The checker warns; make sure the hand-over names the older draft.
4. **Unsafe quote text.** The top quote for delivery partner behaviour (01-12 to 18-12-2026) had a slur and profanity. Never pass an email that quotes such text.
5. **Jira ticket from an earlier period.** An email about one period links a ticket written for an earlier one, so the reader finds different numbers in Jira. Seen 20-12-2026: the delivery email (01-12 to 18-12-2026, 16.9%) linked KAN-6 (01-12 to 15-12-2026, 16.5%). Compare the ticket's period and figures with the email's; the fix is a ticket comment with the new numbers, which needs Aman's yes.
