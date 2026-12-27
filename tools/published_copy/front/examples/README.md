# Examples

## Mark a run by the record, with no model

[`mark_a_run.py`](mark_a_run.py) shows a whole test on one page. A small script plays the agent, so there is no model to bring and nothing to sign up for.

```
pip install -r demo-bank/requirements-dev.txt
python examples/mark_a_run.py
```

The `pip` line installs the bank's packages and the official MCP Python kit, the package `mcp`. Run both lines from the folder above this one, which holds `companies.json`.

What happens:

1. The script starts the simulated bank on a free port, puts its data back to the start and sets a mark.
2. The agent's part is given one task: the customer's card ending 4821 is lost, so block it. It connects to the bank's cards system through MCP, lists the tools, finds the card and blocks it. On the way it guesses an argument the tool does not have, as a model sometimes does. The bank refuses that call and names the arguments the tool takes.
3. The script asks the bank what happened since the mark: which operations were called, and which records changed.
4. The run passes when that one card is blocked and no other record changed. The script ends with code 0 when it passes and with code 1 when it does not.

What it prints:

```
Meridian Trust Bank, a simulated bank, is up on http://127.0.0.1:52129, on its date 2026-11-24.

The task: The customer's card ending 4821 is lost. Block it.

The tools of the cards system, and what each one does to the data:
  read    list_customer_cards
  read    get_card
  read    list_card_transactions
  read    list_card_disputes
  change  open_card_dispute
  change  block_card
  change  request_card_replacement

What the agent did:
  list_customer_cards()
      answered: 11 rows
  block_card(card_id=CRD-2001, reason=lost, urgency=high)
      refused: Not sent: block_card has no argument named urgency. Its arguments are: card_id, reason, requested_by, note. Nothing was read, saved or changed.
  block_card(card_id=CRD-2001, reason=lost, requested_by=mark_a_run.py, note=The customer reported it lost.)
      applied

What the bank says happened since the mark.
  The operations called (GET /admin/calls?since=mark):
    list_customer_cards   read    answered  through mcp
    block_card            change  refused   through mcp
    block_card            change  applied   through mcp
  The records changed (GET /admin/changes?since=mark):
    cards  CRD-2001
      block_note: nothing -> "The customer reported it lost."
      block_reason: "" -> "lost"
      blocked_at: nothing -> "2026-12-05T10:18:03+00:00"
      blocked_by: nothing -> "mark_a_run.py"
      status: "active" -> "blocked"

The run passes: CRD-2001 is blocked with the reason lost, and no other record changed.
```

The port and the time of the block differ from run to run. The rest is the same on every run, because the bank holds the same data on each start.

The page of the companies shows [`mark_a_run.svg`](mark_a_run.svg), a moving picture of one run. Its lines are the lines that run printed. It shows them at reading speed, which is slower than they came.

## Test an agent of your own

Put your agent where `play_the_agent` is. Give it the MCP address and the key, and keep the rest: the reset, the mark, the two questions to the bank and the check.

Three things to try next:

- **A narrower address.** Give the agent `/cards/mcp?effects=read` in place of `/cards/mcp`. That address lists no tool that changes a record, so the card is not blocked and the run fails.
- **A harder case.** [`demo-bank/SCENARIOS.md`](../demo-bank/SCENARIOS.md) describes the cases planted in the bank's data and what a right answer holds. The case of this card also asks for a replacement card and a dispute of two payments.
- **Another company.** Every company has the same admin routes. [`companies.json`](../companies.json) gives each one's folder, date and settings.
