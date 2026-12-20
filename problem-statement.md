# Problem Statement: Monthly Play Store Review Report for Zomato Leadership

Date: 19-12-2026
Owner: Product Manager, Zomato (Android app)
Audience for the report: Zomato leadership team
Frequency: Monthly

## 1. Context

Every month I share a report with the leadership team on what users are saying about the Zomato app on the Google Play Store. Leadership uses it to see how users feel about the app, which problems keep coming up, and whether recent releases made things better or worse.

## 2. Current process (manual)

1. Export the month's Play Store reviews as a CSV.
2. Open the CSV and read through the reviews by hand.
3. Group reviews into themes (delivery delays, refunds, app crashes, payments, customer support, and so on).
4. Count ratings, spot trends, and pick sample quotes.
5. Build the report (charts, summary, top issues) by hand.
6. Send it to the leadership team.

## 3. The problem

Creating the monthly review report is fully manual, so it is slow, inconsistent and hard to scale.

- **Time:** a large chunk of PM time every month goes into exporting, reading, tagging and formatting, instead of acting on the findings.
- **Volume:** Zomato gets thousands of reviews a month. Reading them by hand means sampling, so real issues can be missed.
- **Consistency:** themes and tags depend on who reads the reviews and how much time they have, so month-to-month comparisons are weak.
- **Lag:** the report arrives after the month closes. An issue that spiked in week 1 reaches leadership weeks later.
- **No trend memory:** each month starts from a fresh CSV, so "is this issue getting better or worse" needs manual digging into older files.

## 4. Goal

An automated pipeline that, every month and without manual work:

1. Pulls all Play Store reviews for the Zomato app for that month.
2. Classifies each review by theme, sentiment and severity.
3. Compares the month against previous months.
4. Produces a leadership-ready report (summary, rating trend, top issues, emerging issues, sample quotes, recommended actions).
5. Delivers it to the leadership team on a fixed date, after a quick PM review.

## 5. What the report must answer

- What is the average rating this month, and how did it change from last month?
- What are the top 5 complaint themes, and how many reviews each?
- What is new or spiking this month compared with last month?
- What do users praise?
- Which issues map to a specific app version or release?
- What should the team act on next?

## 6. Success metrics

| Metric | Today | Target |
|---|---|---|
| PM time to produce the report | Several hours of manual work | Under 30 minutes (review and send) |
| Reviews analysed | A sample | 100% of the month's reviews |
| Theme tagging | Manual, varies month to month | Same fixed taxonomy every month |
| Report delivery | Days after month end | Fixed date, within 2 working days of month end |
| Trend comparison | Manual lookup | Automatic vs previous 3 months |

## 7. Constraints and known limits (checked against Google's docs)

- **Play Developer API (Reviews) only returns reviews created or modified in the last week.** A monthly report cannot rely on a single API call at month end. Either pull it daily or weekly and store the reviews, or use the monthly export below.
  Source: https://developers.google.com/android-publisher/reply-to-reviews
- **Play Console provides monthly review reports as CSV files** in a Google Cloud Storage bucket linked to the developer account. This is the most complete source for a monthly report and can be read by a scheduled job.
  Source: https://support.google.com/googleplay/android-developer/answer/6135870
- Access needs a service account with permission on the Play Console account. This needs approval from the Play Console admin.
- Reviews contain user text. Personal data (names, phone numbers, order IDs) must be stripped before the data goes into any AI tool or report.
- Final report goes out only after the PM reviews it. No automatic send to leadership without a human check.

## 8. Out of scope (for now)

- iOS App Store reviews.
- Auto-replying to reviews.
- Real-time alerts (could be a phase 2: a weekly or daily spike alert).

## 9. Open questions

1. Who has admin access to the Play Console, and can a service account be created?
2. Does leadership want the report as an email, a Google Doc, a slide deck, or a dashboard link?
3. Is there an existing theme taxonomy used by support or CX teams that the report should match?
4. Which AI tools are approved for processing user review data inside Zomato?
