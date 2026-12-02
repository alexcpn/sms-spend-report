# sms-spend-report — a Claude Code skill

Turn the bank, card and UPI SMS on your Android phone into a **private household spending report**, then work through it with Claude to correct categories and cut costs.

- Exports SMS over USB with `adb`. **Nothing leaves your machine**: no bank login, no aggregator, no cloud.
- Parses debit SMS from common Indian banks and payment apps (ICICI, Axis, HDFC, IDFC FASTag, PhonePe and UPI), removes duplicate alerts, and separates *spending* from money that only *moved* (card-bill payments, own-account transfers, investments, tax).
- Builds a single self-contained HTML report:
  - income vs monthly spending, stacked by category;
  - a donut chart of where income went;
  - investments and cash tables;
  - shopping vs budget;
  - top payees;
  - a "things to check" list (unknown payees, double-paid bills, missing salary months);
  - a searchable table of every transaction.
- Your personal rules (who's who, salary pattern, balances, budgets) live in a `config.json` next to *your* data, never in the skill.

## Install

```bash
git clone https://github.com/alexcpn/sms-spend-report
cp -r sms-spend-report/sms-spend-report ~/.claude/skills/
```

Then, in Claude Code: *"Download my SMS and tell me where my money goes."*

## You need

- An Android phone with developer mode and USB debugging on, and a USB cable.
- `adb` (Android platform-tools), Python 3 and Chrome (optional, for screenshots).
- [Claude Code](https://claude.com/claude-code).

## How it works

```
adb content query → parse_raw.py → extract_txns.py → categorize.py → build_report.py → report.html
                                         ↑ coverage check: add patterns for missed bank SMS
                                                          ↑ your corrections go into config.json
```

See [`sms-spend-report/SKILL.md`](sms-spend-report/SKILL.md) for the full workflow and
[`references/config.example.json`](sms-spend-report/references/config.example.json) for the config format.

## Privacy

The report contains your whole financial life. Keep `sms_data/`, `config.json` and the report out of any repository. This repo's `.gitignore` already excludes them.

## Limits

- Cards without per-purchase SMS, cash spending, and accounts whose SMS go to another phone are invisible.
- Foreign-currency charges use approximate rates.
- Banks change their SMS formats. The skill tells Claude to check for missed messages and add patterns, and PRs with new bank formats are welcome.

Not financial advice.

## License

MIT
