import streamlit as st

# -----------------------
# CONSTANTS / CONFIG
# -----------------------

MAX_SCHOLARSHIP_EURO = 5000       # ceiling pool
MAX_BUCKET_TOTAL = 45 + 15 + 20 + 15  # 95 max possible score across all buckets

st.set_page_config(
    page_title="TUS Global Scholarship Estimator (Beta)",
    page_icon="🎓",
    layout="centered"
)

# -----------------------
# SCORE HELPERS
# -----------------------

def convert_to_ielts(exam_type, score):
    """
    Convert various English tests to IELTS-equivalent band.
    Raises ValueError if exam_type not supported.
    """
    exam_type = exam_type.strip().upper()

    if score is None or score == "":
        raise ValueError("Score cannot be empty.")

    # If already IELTS
    if exam_type == "IELTS":
        return float(score)

    # TOEFL iBT -> IELTS approx
    if exam_type == "TOEFL":
        s = int(float(score))
        if s >= 102:
            return 7.5
        elif s >= 94:
            return 7.0
        elif s >= 79:
            return 6.5
        elif s >= 60:
            return 6.0
        elif s >= 46:
            return 5.5
        else:
            return 5.0

    # PTE Academic -> IELTS approx
    if exam_type == "PTE":
        s = int(float(score))
        if s >= 76:
            return 8.0
        elif s >= 68:
            return 7.5
        elif s >= 60:
            return 7.0
        elif s >= 54:
            return 6.0
        else:
            return 5.5

    # Duolingo English Test -> IELTS approx
    if exam_type == "DUOLINGO":
        s = int(float(score))
        if s >= 135:
            return 7.5
        elif s >= 125:
            return 7.0
        elif s >= 115:
            return 6.5
        elif s >= 105:
            return 6.0
        else:
            return 5.5

    raise ValueError("Unsupported exam type. Use IELTS, TOEFL, PTE, or DUOLINGO.")


def academic_bucket(percent_score):
    """
    Academic Excellence bucket (updated bands):
    60-65%  -> 5
    65-70%  -> 10
    70-75%  -> 15
    75-80%  -> 20
    80-85%  -> 25
    85-90%  -> 35
    90%+    -> 45
    else    -> 0
    """
    p = float(percent_score)
    if p >= 90:
        return 45
    elif p >= 85:
        return 35
    elif p >= 80:
        return 25
    elif p >= 75:
        return 20
    elif p >= 70:
        return 15
    elif p >= 65:
        return 10
    elif p >= 60:
        return 5
    else:
        return 0


def english_bucket(ielts_band):
    """
    English Test bucket:
    8.0 - 9.0   -> 15
    7.5 - 7.9   -> 10
    7.0 - 7.4   -> 5
    <7.0        -> 0
    """
    b = float(ielts_band)
    if b >= 8.0:
        return 15
    elif b >= 7.5:
        return 10
    elif b >= 7.0:
        return 5
    else:
        return 0


def workex_bucket(years_fulltime):
    """
    Work Experience bucket (full-time only):
    0-3 yrs     -> 10
    3-5 yrs     -> 15
    5+ yrs      -> 20
    0 yrs       -> 0
    """
    y = float(years_fulltime)
    if y >= 5:
        return 20
    elif y >= 3:
        return 15
    elif y > 0:
        return 10
    else:
        return 0


def topcollege_bucket(is_top_college):
    """
    Top Tier College bucket:
    IIT / IIM / IISc / NIT (or equivalent global tier) -> 15
    else -> 0
    """
    return 15 if is_top_college else 0


def confidence_label_from_score(score_percent):
    """
    Convert final score % (0-100) to a human confidence string.
    """
    if score_percent >= 70:
        return "High (≈95% chance)"
    elif score_percent >= 50:
        return "Medium (≈70-80% chance)"
    elif score_percent >= 35:
        return "Low / Borderline (≈40-50% chance)"
    else:
        return "Unlikely (<30% chance)"


def calculate_scholarship(
    final_percentage,
    exam_type,
    exam_score,
    years_experience,
    is_top_college
):
    """
    1. Convert English score -> IELTS band.
    2. Get bucket scores for each category.
    3. Sum them (max 95).
    4. Scale to 0-100.
    5. Map to € based on 5000 cap.
    6. Add confidence band.
    """

    # 1. English normalisation
    ielts_equiv = convert_to_ielts(exam_type, exam_score)

    # 2. Buckets
    acad_score = academic_bucket(final_percentage)           # max 45
    eng_score = english_bucket(ielts_equiv)                  # max 15
    work_score = workex_bucket(years_experience)             # max 20
    tier_score = topcollege_bucket(is_top_college)           # max 15

    total_bucket = acad_score + eng_score + work_score + tier_score  # max 95

    # 3. Scale to 0-100
    final_score_percent = (total_bucket / MAX_BUCKET_TOTAL) * 100

    # 4. Money calc
    est_amount = (final_score_percent / 100) * MAX_SCHOLARSHIP_EURO

    # 5. Confidence
    conf_label = confidence_label_from_score(final_score_percent)

    # Build output
    return {
        "final_score_percent": round(final_score_percent, 2),
        "estimated_scholarship_eur": round(est_amount, 2),
        "confidence": conf_label,
        "ielts_equivalent_used": round(ielts_equiv, 1),
        "breakdown": {
            "academic_bucket": acad_score,
            "english_bucket": eng_score,
            "workex_bucket": work_score,
            "topcollege_bucket": tier_score,
            "total_bucket_raw_out_of_95": total_bucket
        }
    }


# -----------------------
# UI LAYOUT
# -----------------------

st.title("🎓 TUS Global Scholarship Estimator (Beta)")
st.caption("Indicative only. This is not a formal scholarship offer.")

st.markdown(
    """
    TUS is building Ireland’s first transparent scholarship calculator.
    Enter your details to see your **estimated scholarship** and **confidence level**
    even before applying.
    """
)

st.divider()

st.header("1. Your Profile")

col1, col2 = st.columns(2)

with col1:
    final_percentage = st.number_input(
        "Your undergraduate final % (or converted GPA)",
        min_value=0.0,
        max_value=100.0,
        value=78.0,
        step=0.1
    )

    years_experience = st.number_input(
        "Full-time work experience in years (exclude internships)",
        min_value=0.0,
        max_value=40.0,
        value=2.0,
        step=0.5
    )

with col2:
    exam_type = st.selectbox(
        "Your English test",
        ["IELTS", "TOEFL", "PTE", "DUOLINGO"]
    )

    exam_score = st.text_input(
        "Your test score / IELTS band",
        value="7.5",
        help="Examples: IELTS 7.5, TOEFL 95, PTE 68, Duolingo 125"
    )

is_top_college = st.checkbox(
    "My degree is from a recognised top-tier school (IIT / IIM / IISc / NIT or equivalent global tier)"
)

st.divider()
st.header("2. See Your Estimate")

if st.button("Calculate my potential scholarship"):
    try:
        # Parse numeric score safely
        exam_score_val = float(exam_score)

        result = calculate_scholarship(
            final_percentage=final_percentage,
            exam_type=exam_type,
            exam_score=exam_score_val,
            years_experience=years_experience,
            is_top_college=is_top_college
        )

        st.success("Done ✅ Here's your draft estimate:")

        st.metric(
            label="Estimated Scholarship Amount (EUR)",
            value=f"€{result['estimated_scholarship_eur']:,.2f}"
        )

        st.write(f"Confidence: **{result['confidence']}**")
        st.write(f"Overall score: **{result['final_score_percent']} / 100**")
        st.caption(f"(English considered at IELTS-equivalent {result['ielts_equivalent_used']})")

        with st.expander("Show detailed breakdown"):
            st.json(result["breakdown"])

        st.info(
            "This estimate is generated automatically based on the information you provided. "
            "Final scholarship decisions are subject to full admissions and document verification."
        )

    except ValueError as e:
        st.error(
            f"Input error: {str(e)}. Please check your test type or score."
        )
    except Exception as e:
        st.error(
            "Something went wrong. Please review your entries."
        )
        st.exception(e)

st.divider()
st.markdown(
    """
    **How we score you:**

    • Academic performance (up to 45 points)  
    • English language ability (up to 15 points)  
    • Full-time work experience (up to 20 points)  
    • Top-tier university background (up to 15 points)

    Your total (max 95) is scaled to 100.
    That % is then mapped to a maximum scholarship value of €5,000.
    """
)

st.caption("© TUS Global Office · Internal prototype · Do not distribute without approval.")
