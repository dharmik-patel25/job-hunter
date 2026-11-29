
#uses 2 buttons
import streamlit as st

from job_analyser import analyse

st.title("CV to Job Matcher")
cv = st.text_area("Your CV", height=250)
job = st.text_area("Job description", height=250)

if st.button("Analyse"):
    try:
        with st.spinner("Analysing... this can take a while on a laptop"):
            result = analyse(cv, job)
    except (ValueError, RuntimeError) as e:
        st.error(str(e))
    else:
        st.metric("Match score", f"{result.match_score}/100")
        st.write(result.summary)
        for heading, items in [
            ("Matching skills", result.matching_skills),
            ("Missing skills", result.missing_skills),
            ("Suggested CV bullets", result.suggested_cv_bullets),
        ]:
            st.subheader(heading)
            for item in items:
                st.markdown(f"- {item}")