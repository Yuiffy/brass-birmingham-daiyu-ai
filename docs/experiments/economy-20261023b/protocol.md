# Discard preservation follow-up, declared 2026-10-23

The preceding `wide16` round did not pass its four-player self-play gate:
paired mean gain +2.520833 VP, 24-seed bootstrap interval
[-0.083333, +5.072917]. Its remaining fixed-opponent match is retained and
finishes without tuning. Its final seeds are no longer fresh evidence.

This follow-up tests the previously implemented `wide16-discards2` candidate:
16 strategic intents with two discard-card choices each, unit economic weights,
same-turn depth two, discount .65 and score cap 18. It preserves an alternative
card when a Loan, Network, or Develop setup needs a precise card for its reply.
No new rule or weight is tuned against the preceding final results.

The original eight development seeds already show +9.84375 fixed-opponent VP,
95% seed-group bootstrap interval [+5.6875, +14.8125], across 32 rotated games.
Minimum 77, two below-100 finishes, no shortfall sessions. All-seat self-play on
these development seeds is required before freezing the follow-up. Select this
candidate only if both development lower confidence bounds are positive.

Freeze its configuration, source archive, and executable before any new final
seeds. Final seed ranges are declared in `protocol.json`, disjoint from every
preceding study's development and final games:

- Four players: 2026102700..2026102723, 96 seat-rotated fixed-opponent games,
  plus 24 all-baseline and 24 all-candidate self-play games.
- Two players: 2026102800..2026102807, 16 rotated games plus eight controls.
- Three players: 2026102900..2026102907, 24 rotated games plus eight controls.

The gate is unchanged: positive four-player fixed-opponent paired VP and
all-seat self-play table-mean 95% seed-group bootstrap lower bounds; fixed-
opponent win share above .25; no shortfalls or below-50 finishes. Retain baseline
settings in any other player count whose mean paired gain is below -3 VP, or
which introduces a shortfall or below-50 finish. Publish all minima and low-score
counts. The full four-player gate is required for promotion.

Use `--study 20261023b` for every command. Wider search and extra discard choices
increase the computation budget. Results compare policies in this engine; they
are not an expert-human rating. Report both rounds, including the failed first
gate, so the successful result cannot conceal preceding negative evidence.

## Selection before the new final seeds

Development self-play passed: mean 122.40625 versus 113.84375, paired gain
+8.5625, seed-group 95% interval [+2.84375, +14.5], eight games / 32 seat scores.
Minimum 101; no below-100 finishes or shortfall sessions. Along with the
previously completed fixed-opponent development screen, this meets the
predeclared selection criterion. Freeze `wide16-discards2` unchanged.
