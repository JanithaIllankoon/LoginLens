"""Every rule setting in one place (NFR14).

These are the agreed defaults. D8 may change R1 to 5, 8 or 10 and R2 to 4 or 6
using the validation data, and then the values are frozen (D-20).
"""

# add a rule's ID here in the pull request that adds the rule
ENABLED_RULES: tuple[str, ...] = ("R1", "R2", "R3")

WINDOW_MINUTES = 10

R1_MIN_FAILURES = 5
R2_MIN_ACCOUNTS = 4
R3_MIN_FAILURES = 3

# an account is familiar with a source after this many successful sign-ins, on
# this many UTC dates, in this many days before the R2 window starts (D-14)
FAMILIAR_MIN_SUCCESSES = 2
FAMILIAR_MIN_DAYS = 2
FAMILIAR_HISTORY_DAYS = 14
