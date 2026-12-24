"""Every rule setting in one place (NFR14).

These are the agreed defaults. D8 may change R1 to 5, 8 or 10 and R2 to 4 or 6
using the validation data, and then the values are frozen (D-20).
"""

# add a rule's ID here in the pull request that adds the rule
ENABLED_RULES: tuple[str, ...] = ("R1", "R2", "R3")

WINDOW_MINUTES = 10  # how far back every rule looks

R1_MIN_FAILURES = 5  # the 5th failure on one account fires R1
R2_MIN_ACCOUNTS = 4  # the 4th different account failing from one address fires R2
R3_MIN_FAILURES = 3  # a success after 3 or more failures fires R3

# For the R2 priority (D4). An account is familiar with an address after this many
# successful sign-ins, on this many UTC dates, in this many days before the R2
# window starts (D-14).
#   signed in Monday and Thursday    familiar
#   signed in 3 times on Monday      not familiar, only one date
FAMILIAR_MIN_SUCCESSES = 2
FAMILIAR_MIN_DAYS = 2
FAMILIAR_HISTORY_DAYS = 14
