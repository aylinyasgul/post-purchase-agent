"""
app.py  —  Post-Purchase Personalization Agent
Streamlit front-end · light editorial aesthetic

Run:
    pip install streamlit
    export ANTHROPIC_API_KEY=sk-ant-...
    streamlit run app.py
"""

import os

import anthropic
import streamlit as st
from agent import plan, gather_context, generate_email, reflect

# ---------------------------------------------------------------------------
# Brand used to make the demo concrete. Mytheresa is referenced purely as an
# illustrative example of a luxury e-commerce retailer (see DISCLAIMER below).
# Change this single value to rebrand the demo for any retailer.
# ---------------------------------------------------------------------------
BRAND = "Mytheresa"
BRAND_EMAIL = "shopping@mytheresa.com"

DISCLAIMER = (
    "Academic prototype for a university assignment. Mytheresa is used only as an "
    "illustrative example of a luxury e-commerce retailer and this project is not "
    "affiliated with, endorsed by, or connected to Mytheresa. All customers, "
    "products, prices, and brand rules shown are simulated."
)

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title=f"Post-Purchase Agent · {BRAND}",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Product catalogue — curated luxury pieces. Each maps to
# (category, price) so both the category and the purchase value auto-fill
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

SEGMENT_LABELS = {"new": "New Customer", "loyal": "Loyal Customer", "VIP": "VIP"}

# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;0,500;1,300;1,400&family=Inter:wght@300;400;500&display=swap');

/* ── reset Streamlit chrome (keep header so the sidebar toggle stays) ── */
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 3rem; padding-bottom: 4rem; }
section[data-testid="stSidebar"] > div { padding-top: 2rem; }

/* ── base typography ── */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    color: #1a1a1a;
    background-color: #f7f6f3;
}

/* ── wordmark ── */
.wordmark {
    font-family: 'Cormorant Garamond', serif;
    font-weight: 300;
    font-size: 28px;
    letter-spacing: 6px;
    text-transform: uppercase;
    color: #1a1a1a;
    margin: 0;
}
.wordmark-sub {
    font-family: 'Inter', sans-serif;
    font-size: 10px;
    letter-spacing: 3px;
    text-transform: uppercase;
    color: #9a9a9a;
    margin-top: 2px;
}
.header-rule {
    border: none;
    border-top: 1px solid #1a1a1a;
    margin: 12px 0 28px 0;
}

/* ── sidebar labels ── */
.sidebar-section {
    font-size: 10px;
    letter-spacing: 2.5px;
    text-transform: uppercase;
    color: #9a9a9a;
    margin: 20px 0 8px 0;
}

/* ── trace card ── */
.trace-card {
    background: #ffffff;
    border: 1px solid #e8e5de;
    border-top: 3px solid #c9a96e;
    padding: 24px 28px;
    border-radius: 2px;
    margin-bottom: 20px;
}
.trace-title {
    font-size: 10px;
    letter-spacing: 2.5px;
    text-transform: uppercase;
    color: #9a9a9a;
    margin-bottom: 16px;
}
.trace-step {
    display: flex;
    align-items: flex-start;
    gap: 14px;
    padding: 8px 0;
    border-bottom: 1px solid #f0ede8;
    font-size: 13px;
    line-height: 1.5;
}
.trace-step:last-child { border-bottom: none; }
.trace-num {
    font-size: 10px;
    color: #c9a96e;
    font-weight: 500;
    letter-spacing: 1px;
    min-width: 18px;
    padding-top: 2px;
}
.trace-key {
    font-size: 10px;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #1a1a1a;
    font-weight: 500;
    min-width: 72px;
    padding-top: 2px;
}
.trace-val { color: #555; }
.trace-pass {
    display: inline-block;
    font-size: 9px;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    padding: 2px 8px;
    border-radius: 2px;
}
.trace-pass.ok  { background: #e8f5e9; color: #2e7d32; }
.trace-pass.rev { background: #fff3e0; color: #e65100; }

/* ── email preview card ── */
.email-wrap {
    background: #ffffff;
    border: 1px solid #e8e5de;
    border-top: 3px solid #1a1a1a;
    border-radius: 2px;
    overflow: hidden;
    margin-bottom: 20px;
}
.email-meta {
    background: #faf9f7;
    border-bottom: 1px solid #e8e5de;
    padding: 16px 28px;
}
.email-meta-row {
    font-size: 12px;
    color: #9a9a9a;
    display: flex;
    gap: 12px;
    margin-bottom: 4px;
}
.email-meta-row:last-child { margin-bottom: 0; }
.email-meta-label {
    font-size: 9px;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #c9a96e;
    min-width: 52px;
}
.email-body {
    padding: 32px 36px;
    font-family: 'Cormorant Garamond', serif;
    font-size: 17px;
    line-height: 1.9;
    color: #1a1a1a;
    white-space: pre-wrap;
}

/* ── segment pill ── */
.seg-pill {
    display: inline-block;
    font-size: 9px;
    letter-spacing: 2.5px;
    text-transform: uppercase;
    padding: 4px 12px;
    border-radius: 2px;
    margin-bottom: 12px;
    font-weight: 500;
}
.seg-new   { background: #eef4f0; color: #2d6a4f; border: 1px solid #b7d8c4; }
.seg-loyal { background: #eef0f8; color: #2c3e7a; border: 1px solid #b7c0e0; }
.seg-vip   { background: #f7f0ee; color: #7b2d2d; border: 1px solid #dfc0b7; }

/* ── section heading ── */
.section-heading {
    font-size: 10px;
    letter-spacing: 2.5px;
    text-transform: uppercase;
    color: #9a9a9a;
    margin-bottom: 14px;
    margin-top: 4px;
}

/* ── compare label bar ── */
.compare-label {
    font-family: 'Cormorant Garamond', serif;
    font-size: 20px;
    font-weight: 300;
    letter-spacing: 2px;
    color: #1a1a1a;
    margin-bottom: 4px;
}

/* ── empty state ── */
.empty-state {
    text-align: center;
    padding: 100px 0;
    color: #c0bdb8;
}
.empty-state p {
    font-family: 'Cormorant Garamond', serif;
    font-size: 20px;
    font-weight: 300;
    letter-spacing: 1px;
    margin-top: 16px;
}

/* ── tab styling ── */
button[data-baseweb="tab"] {
    font-family: 'Inter', sans-serif !important;
    font-size: 10px !important;
    letter-spacing: 2px !important;
    text-transform: uppercase !important;
}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown(f"""
<p class="wordmark">{BRAND}</p>
<p class="wordmark-sub">Post-Purchase Personalization Agent</p>
<hr class="header-rule">
<p style="font-size:11px;line-height:1.5;color:#9a9a9a;font-style:italic;
          background:#f0ede8;border-left:2px solid #c9a96e;
          padding:8px 12px;margin:-12px 0 22px 0;border-radius:2px;">
  {DISCLAIMER}
</p>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown('<p class="wordmark" style="font-size:18px;letter-spacing:4px;">Configure</p>', unsafe_allow_html=True)
    st.markdown('<hr style="border-top:1px solid #e8e5de;margin:10px 0 20px 0;">', unsafe_allow_html=True)

    st.markdown('<p class="sidebar-section">Customer</p>', unsafe_allow_html=True)
    name    = st.text_input("Name", "Elena", label_visibility="collapsed",
                            placeholder="Customer name")
    segment = st.selectbox("Segment", ["new", "loyal", "VIP"],
                           format_func=lambda s: SEGMENT_LABELS[s],
                           label_visibility="collapsed")

    st.markdown('<p class="sidebar-section">Purchase</p>', unsafe_allow_html=True)
    product  = st.selectbox("Product", list(PRODUCT_CATALOG.keys()),
                            label_visibility="collapsed")
    category, spend = PRODUCT_CATALOG[product]  # both auto-derived from the product
    st.markdown(
        f'<p style="font-size:11px;color:#9a9a9a;margin:-8px 0 6px 2px;">'
        f'Category &middot; <span style="color:#c9a96e;letter-spacing:1px;">{category}</span>'
        f'<span style="margin:0 8px;color:#d8d5ce;">|</span>'
        f'Price &middot; <span style="color:#c9a96e;letter-spacing:1px;">{spend}</span></p>',
        unsafe_allow_html=True,
    )
    date     = st.text_input("Purchase Date", "June 26, 2026",
                              label_visibility="collapsed", placeholder="Date")

    st.markdown('<hr style="border-top:1px solid #e8e5de;margin:20px 0;">', unsafe_allow_html=True)

    single_btn  = st.button("Generate Email", type="primary", use_container_width=True)
    compare_btn = st.button("Compare All Segments", use_container_width=True)

    st.markdown(
        '<p style="font-size:11px;color:#c0bdb8;margin-top:12px;line-height:1.5;">'
        'Compare runs the same product and name through new · loyal · VIP simultaneously.'
        '</p>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
SEGMENT_CLASS = {"new": "seg-new", "loyal": "seg-loyal", "VIP": "seg-vip"}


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


def render_trace(customer, the_plan, context_keys, verdict, issues):
    cls = "ok" if verdict == "PASSED" else "rev"
    label = "Passed" if verdict == "PASSED" else f"Revised · {len(issues)} issue(s)"
    st.markdown(f"""
    <div class="trace-card">
      <p class="trace-title">Agent Trace</p>
      <div class="trace-step">
        <span class="trace-num">01</span>
        <span class="trace-key">Observe</span>
        <span class="trace-val">{customer['name']} &middot; <em>{customer['segment']}</em> &middot; {customer['last_purchase']}</span>
      </div>
      <div class="trace-step">
        <span class="trace-num">02</span>
        <span class="trace-key">Plan</span>
        <span class="trace-val">{the_plan['goal']}</span>
      </div>
      <div class="trace-step">
        <span class="trace-num">03</span>
        <span class="trace-key">Act</span>
        <span class="trace-val">Called {len(context_keys)} tools &mdash; {' &middot; '.join(context_keys)}</span>
      </div>
      <div class="trace-step">
        <span class="trace-num">04</span>
        <span class="trace-key">Generate</span>
        <span class="trace-val">Draft written</span>
      </div>
      <div class="trace-step">
        <span class="trace-num">05</span>
        <span class="trace-key">Reflect</span>
        <span class="trace-val"><span class="trace-pass {cls}">{label}</span></span>
      </div>
    </div>
    """, unsafe_allow_html=True)


def render_email(seg, cust_name, subject, body):
    seg_cls = SEGMENT_CLASS.get(seg, "seg-new")
    body_html = body.replace("\n", "<br>")  # avoid blank lines breaking the HTML block

    subject_row = (
        f'<div class="email-meta-row">'
        f'<span class="email-meta-label">Subject</span><span>{subject}</span>'
        f'</div>'
    ) if subject else ""

    # HTML kept flush-left (no indentation) so Streamlit's markdown parser
    # never mistakes an indented line for a code block.
    html = (
        '<div class="email-wrap">'
        '<div class="email-meta">'
        f'<span class="seg-pill {seg_cls}">{seg}</span>'
        '<div class="email-meta-row">'
        '<span class="email-meta-label">From</span>'
        f'<span>{BRAND} Personal Shopping &lt;{BRAND_EMAIL}&gt;</span>'
        '</div>'
        '<div class="email-meta-row">'
        '<span class="email-meta-label">To</span>'
        f'<span>{cust_name}</span>'
        '</div>'
        f'{subject_row}'
        '</div>'
        f'<div class="email-body">{body_html}</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def run_customer(customer: dict):
    """Run the full agent loop, return (plan, review, final_email, subject, body)."""
    the_plan = plan(customer)
    context  = gather_context(customer)
    tools_used = ["complementary products", "brand guidelines", "customer history"]

    with st.spinner("Writing draft…"):
        draft = generate_email(customer, the_plan, context)
    with st.spinner("Reviewing against brand guidelines…"):
        review = reflect(draft, context)

    verdict = "PASSED" if review["passes"] else "REVISED"
    render_trace(customer, the_plan, tools_used, verdict, review.get("issues", []))

    if not review["passes"]:
        with st.expander("Brand guardian notes"):
            for issue in review["issues"]:
                st.warning(issue)

    subject, body = parse_email(review["revised_email"])
    return subject, body


def explain_api_error(exc: anthropic.APIError) -> str:
    if isinstance(exc, anthropic.AuthenticationError):
        return "Anthropic rejected the API key. Check ANTHROPIC_API_KEY and try again."
    if isinstance(exc, anthropic.RateLimitError):
        return "The API is rate limited right now. Please try again in a minute."
    return "The email could not be generated. Please try again in a minute."


if (single_btn or compare_btn) and not os.getenv("ANTHROPIC_API_KEY"):
    st.info(
        "This demo needs an Anthropic API key. Add ANTHROPIC_API_KEY to a .env file, "
        "or to the app's secrets on Streamlit Cloud. See the README for the steps."
    )
    st.stop()


# ---------------------------------------------------------------------------
# Single email mode
# ---------------------------------------------------------------------------
if single_btn:
    customer = {
        "segment": segment, "name": name,
        "last_purchase": product, "category": category,
        "purchase_value": spend, "last_purchase_date": date,
    }

    left, right = st.columns([1, 1.4], gap="large")

    with left:
        st.markdown('<p class="section-heading">Agent Trace</p>', unsafe_allow_html=True)
        try:
            subject, body = run_customer(customer)
        except anthropic.APIError as exc:
            st.error(explain_api_error(exc))
            st.stop()

    with right:
        st.markdown('<p class="section-heading">Email Preview</p>', unsafe_allow_html=True)
        render_email(segment, name, subject, body)


# ---------------------------------------------------------------------------
# Compare mode
# ---------------------------------------------------------------------------
elif compare_btn:
    segments   = ["new", "loyal", "VIP"]
    seg_labels = SEGMENT_LABELS
    results    = {}
    error      = None

    st.markdown('<p class="section-heading">Running agent across all three segments</p>',
                unsafe_allow_html=True)

    for seg in segments:
        customer = {
            "segment": seg, "name": name,
            "last_purchase": product, "category": category,
            "purchase_value": spend, "last_purchase_date": date,
        }
        with st.expander(f"{seg_labels[seg]}  ·  agent trace", expanded=False):
            try:
                results[seg] = run_customer(customer)
            except anthropic.APIError as exc:
                error = explain_api_error(exc)
                break

    if error:
        st.error(error)
        st.stop()

    st.markdown('<hr style="border-top:1px solid #e8e5de;margin:28px 0 20px 0;">', unsafe_allow_html=True)
    st.markdown('<p class="section-heading">Side-by-side email comparison</p>', unsafe_allow_html=True)

    cols = st.columns(3, gap="medium")
    for col, seg in zip(cols, segments):
        with col:
            st.markdown(f'<p class="compare-label">{seg_labels[seg]}</p>', unsafe_allow_html=True)
            subject, body = results[seg]
            render_email(seg, name, subject, body)


# ---------------------------------------------------------------------------
# Empty state
# ---------------------------------------------------------------------------
else:
    st.markdown("""
    <div class="empty-state">
        <span style="font-size:30px;color:#c9a96e;">◆</span>
        <p>Configure a customer profile and click Generate Email.</p>
    </div>
    """, unsafe_allow_html=True)
