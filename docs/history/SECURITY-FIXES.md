# Fixes N01-N12 (own numbering; B01-B20 and C01-C12 ledgers were not supplied)
Each has a test in backend/test_security.py.
N01 second HTTP entry point. N02 self-service sponsor. N03 join after expiry. N04 challenge visibility.
N05 reward type coercion. N06 duplicate oracle. N07 email on leaderboard. N08 no logout.
N09 rate limit reset on restart. N10 raw errors. N11 unsigned decisions. N12 non-atomic triage.
N12 is preventive: its test also passed on the old code, so the race was not reproduced.
