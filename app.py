"""
app.py: Post-Purchase Personalization Agent, Streamlit front end

Run:
    pip install -r requirements.txt
    export ANTHROPIC_API_KEY=sk-ant-...
    streamlit run app.py
"""

import os
from html import escape

import anthropic
import streamlit as st

from agent import gather_context, generate_email, plan, reflect

# ---------------------------------------------------------------------------
# Brand used to make the demo concrete, purely as an illustrative example.
# Change this single value to rebrand the demo for any retailer.
# ---------------------------------------------------------------------------
BRAND = "Mytheresa"
BRAND_EMAIL = "personal-shopping@example.com"

st.set_page_config(page_title="Post-purchase email agent", page_icon="✉️", layout="wide")

# ---------------------------------------------------------------------------
# Product catalogue: each piece maps to (category, price), so both fill in
# from the chosen product and always stay consistent with it.
# ---------------------------------------------------------------------------
PRODUCT_CATALOG = {
    # Bags
    "Bottega Veneta Andiamo Bag": ("Bags", "€3,800"),
    "The Row Margaux Leather Tote": ("Bags", "€4,990"),
    "Saint Laurent Loulou Shoulder Bag": ("Bags", "€2,650"),
    "Loewe Puzzle Bag": ("Bags", "€2,950"),
    "Hermès-inspired Top Handle": ("Bags", "€3,200"),
    # Shoes
    "The Row Mary Jane Flats": ("Shoes", "€890"),
    "Bottega Veneta Lido Mules": ("Shoes", "€1,150"),
    "Khaite Marfa Ankle Boots": ("Shoes", "€1,480"),
    "Manolo Blahnik Hangisi Pumps": ("Shoes", "€995"),
    # Ready-to-Wear
    "Toteme Wool Tailored Coat": ("Ready-to-Wear", "€1,290"),
    "Loro Piana Cashmere Knit": ("Ready-to-Wear", "€1,650"),
    "Khaite Knit Midi Dress": ("Ready-to-Wear", "€1,420"),
    "The Row Tailored Blazer": ("Ready-to-Wear", "€2,180"),
}

SEGMENT_LABELS = {"new": "New customer", "loyal": "Loyal customer", "VIP": "VIP"}

st.html("""
<style>
.block-container { max-width: 1180px; padding-top: 3.5rem; }
.brief { border-top: 3px solid #5B2A42; padding-top: .9rem; }
.brief h3 { font-size: 1.35rem; font-weight: 500; margin: 0 0 .1rem; padding: 0; }
.brief .who { color: #6B5A63; margin: 0 0 1rem; min-height: 3em; }
.brief dt { font-weight: 500; margin-top: .7rem; }
.brief dl { margin: 0 !important; padding: 0 !important; }
.brief dt, .brief dd { margin-left: 0 !important; padding-left: 0 !important; }
.email { border: 1px solid #DCD2D8; box-shadow: 0 10px 30px -18px rgba(91,42,66,.45); }
.email-head { padding: 1rem 1.6rem; background: #F3EFF2; font-size: .95rem; }
.email-head p { margin: .1rem 0; }
.email-head .subject { font-size: 1.15rem; font-weight: 500; margin-top: .4rem; }
.email-body { padding: 1.6rem; font-family: 'Cormorant Garamond', Georgia, serif;
              font-size: 1.3rem; font-weight: 500; line-height: 1.55; max-width: 38em; }
</style>
""")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def parse_email(raw: str):
    """Extract a clean subject + body from the model output.

    Handles markdown the model sometimes adds: a bold '**Subject:**' label,
    a '---' divider after it, and stray '**' emphasis in the body. We render
    the email as plain serif text, so all markdown is stripped out.
    """
    subject = ""
    out_lines = []

    for line in raw.strip().splitlines():
        stripped = line.strip()
        # strip leading markdown markers (#, *, >, spaces) for detection
        cleaned = stripped.lstrip("#*>- ").strip()

        # pull out the subject line, however it's formatted
        if not subject and cleaned.lower().startswith("subject:"):
            subject = cleaned.split(":", 1)[1].strip().strip("*").strip()
            continue

        # drop markdown horizontal rules used as dividers
        if stripped in ("---", "***", "___"):
            continue

        out_lines.append(line)

    body = "\n".join(out_lines).strip()
    # remove any remaining bold/heading markers — we don't render markdown
    body = body.replace("**", "").lstrip("# ").strip()
    return subject, body


def explain_api_error(exc: anthropic.APIError) -> str:
    if isinstance(exc, anthropic.AuthenticationError):
        return "Anthropic rejected the API key. Check ANTHROPIC_API_KEY and try again."
    if isinstance(exc, anthropic.RateLimitError):
        return "The API is rate limited right now. Please try again in a minute."
    return "The email could not be generated. Please try again in a minute."


def show_brief(segment: str) -> None:
    """The strategy the agent follows for a segment, and what it knows about the customer."""
    strategy = plan({"segment": segment})
    history = gather_context({"segment": segment, "category": category})["customer_history"]
    st.html(f"""
<div class="brief">
  <h3>{SEGMENT_LABELS[segment]}</h3>
  <p class="who">{escape(history["engagement"])}</p>
  <dl>
    <dt>Goal</dt><dd>{escape(strategy["goal"])}</dd>
    <dt>Tone</dt><dd>{escape(strategy["tone"])}</dd>
    <dt>Suggesting other pieces</dt><dd>{escape(strategy["cross_sell"])}</dd>
    <dt>Exclusivity</dt><dd>{escape(strategy["exclusivity"])}</dd>
  </dl>
</div>""")


def show_email(subject: str, body: str) -> None:
    body_html = escape(body).replace("\n", "<br>")
    st.html(f"""
<div class="email">
  <div class="email-head">
    <p>From {BRAND} Personal Shopping &lt;{BRAND_EMAIL}&gt;</p>
    <p>To {escape(name)}</p>
    <p class="subject">{escape(subject) or "No subject"}</p>
  </div>
  <div class="email-body">{body_html}</div>
</div>""")


def run_customer(segment: str) -> dict:
    """Run the full agent loop for one customer, showing each step as it happens."""
    customer = {
        "segment": segment, "name": name,
        "last_purchase": product, "category": category,
        "purchase_value": spend, "last_purchase_date": date,
    }
    label = SEGMENT_LABELS[segment]
    with st.status(f"{label}: planning") as status:
        the_plan = plan(customer)
        st.write(f"**Observe.** {name}, {label.lower()}, bought the {product}.")
        st.write(f"**Plan.** {the_plan['goal']}")
        context = gather_context(customer)
        st.write("**Act.** Looked up matching pieces, brand rules and customer history.")

        status.update(label=f"{label}: writing the draft")
        draft = generate_email(customer, the_plan, context)
        st.write("**Generate.** The writer model drafted the email.")

        status.update(label=f"{label}: checking brand rules")
        review = reflect(draft, context)
        issues = review.get("issues", [])
        if review["passes"]:
            st.write("**Reflect.** The brand guardian approved the draft.")
            status.update(label=f"{label}: approved as written", state="complete")
        else:
            st.write("**Reflect.** The brand guardian revised the draft:")
            for issue in issues:
                st.write(f"- {issue}")
            fixes = "1 fix" if len(issues) == 1 else f"{len(issues)} fixes"
            status.update(label=f"{label}: revised, {fixes}", state="complete")

    subject, body = parse_email(review["revised_email"])
    return {"subject": subject, "body": body}


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
st.title("One purchase, three different emails")
st.markdown(
    "An AI agent writes the follow-up email after a luxury purchase. It adapts to how well the "
    "shop knows the customer, and a second model checks every draft against the brand's rules."
)

a, b, c, d = st.columns([1.1, 1.3, 2.2, 1.3])
name = a.text_input("Customer name", "Elena")
segment = b.selectbox("Customer type", list(SEGMENT_LABELS), format_func=SEGMENT_LABELS.get)
product = c.selectbox(
    "Bought", list(PRODUCT_CATALOG),
    format_func=lambda item: f"{item}, {PRODUCT_CATALOG[item][1]}",
)
date = d.text_input("Purchase date", "June 26, 2026")
category, spend = PRODUCT_CATALOG[product]

one, three, _ = st.columns([1, 1, 2.2])
single_btn = one.button("Write the email", type="primary", width="stretch")
compare_btn = three.button("Compare all three types", width="stretch")

st.space("small")

if single_btn or compare_btn:
    if not os.getenv("ANTHROPIC_API_KEY"):
        st.info(
            "Writing emails needs an Anthropic API key. Add ANTHROPIC_API_KEY to a .env file, "
            "or to the app's secrets on Streamlit Cloud. You can still see each plan below."
        )
        single_btn = compare_btn = False

try:
    if single_btn:
        left, right = st.columns([1, 1.5], gap="large")
        with left:
            email = run_customer(segment)
            show_brief(segment)
        with right:
            show_email(**email)
    elif compare_btn:
        for column, kind in zip(st.columns(3, gap="medium"), SEGMENT_LABELS):
            with column:
                show_email(**run_customer(kind))
    else:
        st.subheader("How the agent plans for each customer")
        for column, kind in zip(st.columns(3, gap="large"), SEGMENT_LABELS):
            with column:
                show_brief(kind)
except anthropic.APIError as exc:
    st.error(explain_api_error(exc))

st.divider()
st.caption(
    f"Academic prototype for a university assignment. {BRAND} is only an illustrative example; this "
    "project is not affiliated with or endorsed by it. All customers, products, prices and brand "
    "rules are simulated. [Code on GitHub](https://github.com/aylinyasgul/post-purchase-agent)"
)
