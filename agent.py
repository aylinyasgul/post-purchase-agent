"""
agent.py
--------
Post-Purchase Personalization Agent.

Observe → Plan → Act → Generate → Reflect loop.
Writer/critic split: one model call generates the email, a second
reviews it as a brand guardian.

SETUP:
    pip install anthropic
    export ANTHROPIC_API_KEY=sk-ant-...   # from https://console.anthropic.com
    python run.py
"""

import json
import anthropic

import tools

# Load ANTHROPIC_API_KEY from a local .env file if one exists, so the key
# never lives in the code. Falls back to the OS environment variable.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from environment / .env

# Haiku 4.5 is the most cost-effective model — well suited for a
# focused text-generation task like email copywriting.
MODEL = "claude-haiku-4-5"

# Brand used illustratively as an example luxury e-commerce retailer.
BRAND = "Mytheresa"


# ---------------------------------------------------------------------------
# STEP 2 - PLAN   (pure Python, no LLM)
# ---------------------------------------------------------------------------
def plan(customer: dict) -> dict:
    segment = customer["segment"]
    strategy = {
        "new": {
            "goal": "Welcome into the brand world; build belonging, not upsell.",
            "tone": "Warm, reassuring, quietly elegant. Make them feel they chose well.",
            "cross_sell": "Soft. One accessory at most, framed as styling, not selling.",
            "exclusivity": "Low — focus on storytelling and craftsmanship.",
        },
        "loyal": {
            "goal": "Deepen the relationship and reward attentiveness with relevance.",
            "tone": "Familiar and knowledgeable, like a stylist who remembers them.",
            "cross_sell": "Moderate. Connect to taste shown in past purchases.",
            "exclusivity": "Medium — hint at newness and curated picks.",
        },
        "VIP": {
            "goal": "Reinforce status; make them feel individually attended to.",
            "tone": "Personal-stylist energy. Confident, intimate, never transactional.",
            "cross_sell": "Precise. One exceptional piece, early-access framing.",
            "exclusivity": "High — private access, first look, personal contact.",
        },
    }
    chosen = strategy.get(segment, strategy["new"])
    chosen["segment"] = segment
    return chosen


# ---------------------------------------------------------------------------
# STEP 3 - ACT (tool use) — calls tools.py helpers
# ---------------------------------------------------------------------------
def gather_context(customer: dict) -> dict:
    return {
        "complementary_products": tools.get_complementary_products(customer["category"]),
        "brand_guidelines": tools.get_brand_guidelines(),
        "customer_history": tools.get_customer_history(customer["segment"]),
    }


# ---------------------------------------------------------------------------
# STEP 4 - GENERATE (Claude as writer)
# ---------------------------------------------------------------------------
def generate_email(customer: dict, plan: dict, context: dict) -> str:
    system_prompt = f"""You are a senior CRM copywriter for {BRAND}, a luxury e-commerce retailer.
You write post-purchase emails that feel personally crafted, never templated.

BRAND VOICE:
{json.dumps(context['brand_guidelines'], indent=2)}

STRATEGY FOR THIS CUSTOMER (segment: {plan['segment']}):
- Goal: {plan['goal']}
- Tone: {plan['tone']}
- Cross-sell approach: {plan['cross_sell']}
- Exclusivity level: {plan['exclusivity']}

Write a short post-purchase email. Reference the specific item purchased.
Respect the brand voice rules exactly.

OUTPUT FORMAT — follow exactly:
- First line must be: Subject: <the subject line>
- Then one blank line, then the email body.
- Plain text only. No markdown, no asterisks, no bold, no '---' dividers,
  no headings. Just the subject line and the body."""

    user_prompt = f"""Customer profile:
{json.dumps(customer, indent=2)}

Customer history:
{json.dumps(context['customer_history'], indent=2)}

Complementary pieces available to reference (use at most what the strategy allows):
{json.dumps(context['complementary_products'], indent=2)}"""

    response = client.messages.create(
        model=MODEL,
        max_tokens=1000,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return response.content[0].text.strip()


# ---------------------------------------------------------------------------
# STEP 5 - REFLECT (Claude as critic)
# ---------------------------------------------------------------------------
def reflect(draft: str, context: dict) -> dict:
    system_prompt = f"""You are a brand guardian at {BRAND} reviewing a draft email
before it is sent. Be strict. Luxury brand integrity matters more than warmth.

BRAND GUIDELINES TO ENFORCE:
{json.dumps(context['brand_guidelines'], indent=2)}

Review the draft. Check specifically for: discount/urgency language, exclamation
marks, generic phrases ('valued customer'), being too salesy, or not referencing
the specific item.

Respond ONLY with valid JSON (no markdown fences), in this exact shape:
{{"passes": true/false, "issues": ["..."], "revised_email": "..."}}

If it passes cleanly, set passes=true, issues=[], and put the original text in
revised_email. If it fails, fix it and put the corrected email in revised_email."""

    response = client.messages.create(
        model=MODEL,
        max_tokens=1200,
        system=system_prompt,
        messages=[{"role": "user", "content": f"Draft to review:\n\n{draft}"}],
    )
    raw = response.content[0].text.strip()
    # Strip markdown fences in case the model wraps the JSON anyway
    raw = raw.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"passes": True, "issues": ["(reflection parse failed — kept draft)"], "revised_email": draft}


# ---------------------------------------------------------------------------
# THE FULL LOOP
# ---------------------------------------------------------------------------
def run_agent(customer: dict, verbose: bool = True) -> dict:
    trace = {"customer": customer}

    if verbose:
        print(f"\n{'='*70}\nOBSERVE  → {customer['name']} ({customer['segment']}) bought {customer['last_purchase']}")

    the_plan = plan(customer)
    trace["plan"] = the_plan
    if verbose:
        print(f"PLAN     → goal: {the_plan['goal']}")

    context = gather_context(customer)
    trace["tools_called"] = ["get_complementary_products", "get_brand_guidelines", "get_customer_history"]
    if verbose:
        print(f"ACT      → called {len(trace['tools_called'])} tools for context")

    draft = generate_email(customer, the_plan, context)
    trace["draft"] = draft
    if verbose:
        print("GENERATE → draft written")

    review = reflect(draft, context)
    trace["review"] = review
    if verbose:
        verdict = "PASSED" if review["passes"] else f"REVISED ({len(review['issues'])} issues)"
        print(f"REFLECT  → {verdict}")
        if not review["passes"]:
            for issue in review["issues"]:
                print(f"           - {issue}")

    trace["final_email"] = review["revised_email"]
    return trace
