# sms-spend-report — a Claude Code skill

Turn the bank, card and UPI SMS on your Android phone into a **private household spending report**, then work through it with Claude to correct categories and cut costs.

- Exports SMS over USB with `adb`. **No bank login, no aggregator, no third-party app:** the scripts make no network calls and the report is a local file. The AI agent does send what it reads (SMS snippets, payee names, amounts and your answers) to its model provider. See the disclaimer below.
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

![Example report built from fictional demo data](docs/report.png)
<sub>Example report built from **fictional** demo data (`examples/`). No real person's finances are shown. The live HTML also has hover tooltips, category and payee tables, a "things to check" list and a searchable transaction table.</sub>

## Try it without your own data

```bash
python3 examples/make_demo_sms.py demo_raw.txt          # a fictional household's year of bank SMS
S=sms-spend-report/scripts; C=examples/demo_config.json
python3 $S/parse_raw.py demo_raw.txt inbox.csv
python3 $S/extract_txns.py inbox.csv txns.csv $C
python3 $S/categorize.py txns.csv txns_cat.csv $C
python3 $S/build_report.py txns_cat.csv inbox.csv $C demo_report.html   # open in a browser
```

## ⚠️ Disclaimer — read before running

**Your SMS inbox is one of the most sensitive things you own.** Besides every payment, it holds account numbers, balances, OTPs, names of family members and the people you pay. When you run this skill, an AI agent reads that data and sends parts of it to its model provider.

**Use only an AI model and provider you trust with your bank statements:**
- ✅ Use it with **Claude Code** (Anthropic) or a comparable first-party tool or API from a major provider, such as OpenAI, with an account whose data-retention and training settings you have checked.
- ❌ Avoid model routers or aggregators that send your prompts to unknown or free third-party hosts, and models from providers whose logging, retention or security you can't verify. This applies even when the client tool itself is fine (for example OpenCode or other open-source agents pointed at such a backend). You don't know who stores your prompts, for how long, or how well they're protected against a breach.
- ❌ Don't run it on a shared or work computer, or one you don't control.

**Also:**
- **SMS content is untrusted input.** Spam and phishing SMS sit in the same inbox and can contain text designed to manipulate an AI agent. Run it with an agent that asks before taking actions (Claude Code's default permission prompts), and don't approve actions you didn't ask for. This matters most for anything that touches your browser, accounts or payments.
- **What leaves your machine.** The scripts make no network calls, but the agent sends the text it reads to its model provider: SMS lines it inspects while fixing formats, payee names and amounts, and everything you tell it. To limit this, ask it to work from summaries (counts and templates with numbers masked) rather than printing raw SMS. Keep `sms_data/`, `config.json` and the HTML report private, never commit them (the `.gitignore` blocks them), and delete the raw dump when you're done if you don't need it.
- **The numbers can be wrong.** SMS formats vary and some payments send no SMS at all. Check the important figures against your bank statements before you rely on them.
- **Not financial, tax or legal advice.** The report and any suggestions are informational only. Talk to a qualified adviser for decisions.
- **No warranty.** It's provided as is under the MIT licence. You use it at your own risk, and the authors aren't liable for data exposure, losses or decisions made from its output.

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


## License

MIT
