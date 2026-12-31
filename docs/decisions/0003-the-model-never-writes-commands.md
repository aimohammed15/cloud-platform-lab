# 3. The model never writes commands

**Decision.** The model returns IDs of runbook steps. The code looks up each ID and copies the command from the runbook. Unknown IDs are dropped, and any free text that looks like a command or a link is removed.

**Why.** Alert text is untrusted. Anyone who can write to a log can put words in an alert, including "ignore your instructions". A tired engineer may paste whatever they're given. Asking the model nicely isn't a control. Leaving no path for an invented command is.

**What it costs.** The model can't suggest a fix that isn't in a runbook, even a good one. That's intended: a fix worth suggesting is worth reviewing and adding to the runbook.

**Not covered.** The model can still pick the wrong runbook or a poor order. That's why commands that change something are marked, and why a person runs them.
