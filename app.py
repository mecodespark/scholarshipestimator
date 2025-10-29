import streamlit as st

# -----------------------
# CONFIG / CONSTANTS
# -----------------------

MAX_SCHOLARSHIP_EURO = 5000  # base pool
SCHOLARSHIP_CAP_PERCENT = 100  # safety cap

# Weight of each dimension in final score (out of 100 total)
WEIGHT_ACADEMIC = 45
WEIGHT_ENGLISH = 15
WEIGHT_WORKEX = 25
WEIGHT_TOPCOLLEGE = 15


# -----------------------
# CORE LOGIC
# -----------------------

def convert_to_ielts(exam_type, score):
    """
    Convert test score from IELTS / TOEFL / PTE / DUOLINGO to IELTS band (float).
    Raises ValueError if exam_type unsupported or score invalid.
    """

    exam_type = exam_type.strip().upper()

    # Basic sanity
    if score is None:
        raise ValueError("Score cannot be empty.")

    # Already IELTS
    if exam_type == "IELTS":
        return float(score)

    # TOEFL iBT → IELTS approx mapping
    if exam_type == "TOEFL":
        s = int(score)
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

    # PTE Academic → IELTS approx mapping
    if exam_type == "PTE":
        s = int(score)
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

    # Duolingo English Test → IELTS approx mapping
    if exam_type == "DUOLINGO":
        s = int(score)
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


def academic_raw_percent(percentage):
    """
    Returns the raw scholarship % bucket for academics alone,
    before applying the global weight.
    """
    p = float(percentage)
    if p >= 85:
        return 40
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


def english_raw_percent(ielts_band):
    """
    Returns raw % bucket for English score alone,
    before applying the global weight.
    """
    b = float(ielts_band)
    # Updated from screenshot:
    # 8 - 9  -> 15%
    # 7.5-8  -> 10%
    # 7 -7.5 -> 5%
    # <7     -> 0%
    if b >= 8.0:
        return 15
    elif b >= 7.5:
        return 10
    elif b >= 7.0:
        return 5
    else:
        return 0


def workex_raw_percent(years_fulltime):
    """
    Returns raw % bucket for work ex alone,
    before applying weight.
    Uses new rule:
        0-3  ->10%
        3-5  ->15%
        5+   ->20%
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


def topcollege_raw_percent(is_top_college):
    """
    Flat % if from IIT / IIM / IISc / NIT etc.
    Now 15% flat.
    """
    return 15 if is_top_college else 0


def weighted_component(raw_percent, weight):
    """
    We take a bucket score like "Academic: 40%" and map it into
    its contribution to the final 100-point composite using its weight.

    Example:
        - Academic weight = 45
        - Candidate academic_raw_percent = 40 (out of that category's max)
        We normalise: raw_percent / 100 * weight
    """
    return (raw_percent / 100.0) * weight


def calculate_scholarship(
    final_percentage,
    exam_type,
    exam_score,
    years_experience,
    is_top_college
):
    """
    Full pipeline:
    1. Convert language score to IELTS equivalent.
    2. Get raw % buckets for each area.
    3. Weight them by the category weights.
    4. Sum to get final composite score (0-100).
    5. Convert score -> € amount from MAX_SCHOLARSHIP_EURO.
    6. Add a 'confidence' label to show how strong they look.
    """

    # step 1: english -> IELTS band with validation
    ielts_equiv = convert_to_ielts(exam_type, exam_score)

    # step 2: buckets
    academic_bucket = academic_raw_percent(final_percentage)
    english_bucket = english_raw_percent(ielts_equiv)
    workex_bucket = workex_raw_percent(years_experience)
    topcollege_bucket = topcollege_raw_percent(is_top_college)

    # step 3: apply weights
    academic_weighted = weighted_component(academic_bucket, WEIGHT_ACADEMIC)
    english_weighted = weighted_component(english_bucket, WEIGHT_ENGLISH)
    workex_weighted = weighted_component(workex_bucket, WEIGHT_WORKEX)
    topcollege_weighted = weighted_component(topcollege_bucket, WEIGHT_TOPCOLLEGE)

    # step 4: total score (out of 100)
    total_score = (
        academic_weighted
        + english_weighted
        + workex_weighted
        + topcollege_weighted
    )

    # safety cap
    if total_score > SCHOLARSHIP_CAP_PERCENT:
        total_score = SCHOLARSHIP_CAP_PERCENT

    # step 5: map score to €
    # If score = 60, amount = 0.60 * 5000 = 3000
    est_amount = (total_score / 100.0) * MAX_SCHOLARSHIP_EURO

    # step 6: confidence heuristic
    # you can tune this rule to be more sophisticated later
    if total_score >= 60:
        confidence_label = "High (≈95% chance)"
    elif total_score >= 40:
        confidence_label = "Medium (≈70-80% chance)"
    elif total_score >= 25:
        confidence_label = "Low/Borderline (≈40-50% chance)"
    else:
        confidence_label = "Unlikely (<30% chance)"

    # Build structured response
    return {
        "total_score_out_of_100": round(total_score, 2),
        "estimated_scholarship_eur": round(est_amount, 2),
        "confidence": confidence_label,
        "ielts_equivalent_used": ielts_equiv,
        "breakdown_raw": {
            "academic_bucket_%": academic_bucket,
            "english_bucket_%": english_bucket,
            "workex_bucket_%": workex_bucket,
            "topcollege_bucket_%": topcollege_bucket
        },
        "breakdown_weighted": {
            "academic_weighted": round(academic_weighted, 2),
            "english_weighted": round(english_weighted, 2),
            "workex_weighted": round(workex_weighted, 2),
            "topcollege_weighted": round(topcollege_weighted, 2)
        }
    }


# -----------------------
# STREAMLIT FRONTEND
# -----------------------

st.set_page_config(
    page_title="TUS Global Scholarship Estimator (Beta)",
    page_icon="🎓",
    layout="centered"
)

st.title("🎓 TUS Global Scholarship Estimator (Beta)")
st.caption("This is a draft prototype. Results are indicative, not an official offer.")

st.markdown(
    """
    **Why this matters:**  
    TUS is building Ireland’s first transparent, multi-factor scholarship model.
    We assess academic strength, English readiness, work experience, and college background
    — not just grades — and give you an instant estimate *before you even apply*.
    """
)

st.divider()

st.header("Step 1: Tell us about yourself")

col1, col2 = st.columns(2)

with col1:
    final_percentage = st.number_input(
        "Your undergraduate final % (or GPA converted to %)",
        min_value=0.0,
        max_value=100.0,
        value=75.0,
        step=0.1
    )

    years_experience = st.number_input(
        "Full-time work experience in years (internships = 0)",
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
        "Your score / band",
        value="7.0",
        help="Example: IELTS 7.5, TOEFL 95, PTE 68, Duolingo 125"
    )

is_top_college = st.checkbox(
    "I studied at a recognised top-tier institution (IIT / IIM / IISc / NIT or equivalent global top school)"
)

st.divider()
st.header("Step 2: Get your estimate")

if st.button("Calculate my potential scholarship"):
    try:
        # convert score field to float for safety
        exam_score_val = float(exam_score)

        result = calculate_scholarship(
            final_percentage=final_percentage,
            exam_type=exam_type,
            exam_score=exam_score_val,
            years_experience=years_experience,
            is_top_college=is_top_college
        )

        st.success("Calculation complete ✅")

        st.subheader("Your estimated outcome")
        st.metric(
            label="Estimated scholarship amount (EUR)",
            value=f"€{result['estimated_scholarship_eur']:,.2f}"
        )

        st.write(
            f"Estimated award confidence: **{result['confidence']}**"
        )

        st.write(
            f"Composite score: **{result['total_score_out_of_100']} / 100**"
        )

        st.caption(
            f"(We based English readiness on IELTS-equivalent band ~{result['ielts_equivalent_used']})"
        )

        with st.expander("See detailed breakdown"):
            st.write("Raw category performance (before weighting):")
            st.json(result["breakdown_raw"])

            st.write("Weighted contribution to final score:")
            st.json(result["breakdown_weighted"])

        st.info(
            "Reminder: This is an indicative calculator, not a legally binding offer. "
            "Final scholarship is subject to admissions review."
        )

    except ValueError as e:
        st.error(
            f"Input error: {str(e)}. "
            "Check your English test type/score or other fields."
        )
    except Exception as e:
        st.error(
            "Something went wrong while calculating. Please review your entries."
        )
        st.exception(e)


st.divider()
st.markdown(
    """
    **How we score you (internally):**

    - Undergrad Marks / GPA → 45% weight  
    - English Test (IELTS-equivalent) → 15% weight  
    - Work Experience (full-time, not internship) → 25% weight  
    - Top-Tier College Background → 15% weight  

    Max headline scholarship shown here is €5,000.
    """
)

st.caption("© TUS Global Office · Draft internal tool · Do not circulate externally without approval.")
