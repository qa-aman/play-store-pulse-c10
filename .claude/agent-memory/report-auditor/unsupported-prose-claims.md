---
name: unsupported-prose-claims
description: Compare/pulse reports where all numbers match but prose adds claims (both apps, users plural, causes) that no data field or quote supports
type: project
---

Class: the numbers recompute exactly, but sentences around them add a claim the data does not carry. Seen 20-12-2026 in the Zomato vs Swiggy compare report (11-2026): "Both apps get orders marked delivered that never arrived" (no field or quote says it), "Both get refused or partial refunds" (quotes were about coupons and expired Swiggy money), "Swiggy users report a penalty" (one quote), and an ask that said "low-star" while the metric (reply rate) covers all reviews.

**Why:** shares and gaps are checked by script; wording is not.
**How to apply:** for every sentence after a number, find the field or quote that backs each noun ("both", "users", cause words); check the base (all vs low-star) named in an ask matches the metric's base. Hypotheses not in the data must be cut or marked as outside the data.

Seen again 20-12-2026 (second compare audit, 11-2026): "biggest theme for Zomato" said of late delivery (17.2%) while support was 30.0% (rank only among Zomato-ahead themes); an ask built on a claim the checkers dropped (refund); "the cited reviews" describe cases that are not in the masked quote fields (only one quote per theme exists); two asks tagged "Customer support" though one is about food quality. Check: rank words against the full theme list, and "cited" against the quote fields.

Seen again 20-12-2026 (third compare audit, 11-2026, all numbers recomputed exactly): "Reading the raw reviews, some also mention ..." asides sit outside every data field (true in raw text, but 1 to 30 reviews each, no ids), and an ask narrowed a broad theme ("spoiled-food complaints" for a theme that also covers cold, stale, smell). Check: an ask names the theme as the metric defines it; asides from raw reading need a count and a review id or must be cut.

Seen again 20-12-2026 (fourth compare audit, 11-2026, every share, gap, winner and quote recomputed exactly): complaint shares described as "of Zomato low-star reviews" when the base is low-star reviews with more than 20 characters of text (2501, not all low-star); an ask narrowed the payment theme (payment deducted or failed, UPI, COD) to "when cash on delivery is switched off", a cause backed by one quote. Check: the base words in every complaint line, and ask nouns against the theme pattern.
