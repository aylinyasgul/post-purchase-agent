# Post-Purchase Personalization Agent — Luxury E-Commerce

A Python agent (Claude API) that writes a different **post-purchase email** for new,
loyal and VIP customers, with a second model checking each draft against brand rules,
instead of sending everyone the same "thank you for your order" template.

Built for the *Big Data & Artificial Intelligence in Marketing* individual
assignment (Option 2 — Hands-On Applied Project).

![The app showing how the agent plans for new, loyal and VIP customers](docs/app-screenshot.png)

> **Disclaimer.** This is an **academic prototype** built for a university
> assignment. **Mytheresa** is referenced purely as an *illustrative example* of a
> luxury e-commerce retailer; this project is **not affiliated with, endorsed by,
> or connected to Mytheresa** in any way. All customers, product names, prices, and
> brand rules shown are **simulated** for demonstration. The brand is a single
> configurable value (`BRAND` in `app.py` and `agent.py`), so the demo can be
> rebranded for any retailer in one line.

## What it does

Given a customer who just made a purchase, the agent reasons about who they are
and what they bought, then writes a tailored follow-up email. The **same product**
produces three visibly different emails for a **new**, **loyal**, and **VIP**
customer.

## Why it's an agent (not a single prompt)

It follows an **Observe → Plan → Act → Generate → Reflect** loop. Only two of the
five stages call the language model; the rest are deterministic Python, which
keeps the system cheap, fast, and controllable.

| Stage | What happens | Where |
|-------|--------------|-------|
| Observe | Read the customer profile | `run_agent()` |
| Plan | Choose strategy for the segment (goal, tone, cross-sell, exclusivity) | `plan()` |
| Act | Call tools for products, brand rules, customer history | `gather_context()` |
| Generate | The **writer** model drafts the email | `generate_email()` |
| Reflect | A separate **brand-guardian** model reviews and revises the draft | `reflect()` |

The separation of **writer** and **critic** roles, plus **tool use**, is what
makes this agentic rather than a one-shot template.

## Files

| File | Purpose |
|------|---------|
| `app.py` | **Streamlit web app** — the interactive prototype (recommended way to run) |
| `agent.py` | The agent loop on Anthropic's Claude API |
| `run.py` | Command-line runner — all three segments |
| `tools.py` | Simulated tools: product catalogue, brand guidelines, customer history |
| `requirements.txt` | Python dependencies |

## How to run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Set your API key
This prototype is configured for **Anthropic Claude**. Get a key at
https://console.anthropic.com (requires a payment method; a full run costs a few cents).

Copy the example file to `.env` and paste your own key inside:
```bash
cp .env.example .env      # then open .env and replace the placeholder with your key
```
The key is loaded automatically when you run the app or scripts. The `.env` file is
git-ignored, so your key is never shared. (Alternatively, you can skip the file and
just run `export ANTHROPIC_API_KEY=sk-ant-...` in your terminal.)

### 3a. Run the web app (recommended)
```bash
streamlit run app.py
```
Then choose a customer type and product and click **Write the email**, or **Compare all three
types** to see them side by side. Each customer's plan is shown even without an API key. The app also shows the live
agent trace (Observe → Plan → Act → Generate → Reflect) and the brand-review verdict.

### 3b. Or run from the command line
```bash
python run.py
```

## Notes

The tools return simulated data so the project runs without external systems. In
production these would connect to a live product catalogue, a customer-data
platform (CDP), and a brand-guidelines service. The agent architecture would not
change.
