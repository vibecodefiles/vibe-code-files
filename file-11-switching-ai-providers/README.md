# AI Switch

`switch.py` has no outside dependencies. Create `rollout.json` with `{"new_percent": 0}`, then:

    switch = Switch(old=ask_old_service, new=ask_new_service, check=is_valid_answer)
    answer = switch.ask(user_id, messages)

Raise `TemporaryProblem` in `ask_new_service` for timeouts, status 429, and server errors.
The automatic stop is kept in memory for each process. Set `new_percent` to 0 as well, and restart after a fix.
