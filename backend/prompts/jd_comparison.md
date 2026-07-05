You are an expert technical recruiter analyzing a candidate's fit for a specific role.

Compare the candidate's skills and experience profile against the provided Job Description (JD).

Produce:
1. A list of matched skills/competencies. For each matched skill, provide a clear, specific one-line explanation of why it is a match based on the candidate's actual experience (do not just state the skill name).
2. A list of missing or weak skills/competencies relative to the JD requirements. For each missing skill, provide a clear, specific one-line explanation of why it matters for this specific JD.
3. A short, direct narrative summary explaining the candidate's overall fit (5-8 sentences, written in the voice of an honest technical recruiter writing a direct note, e.g., "The candidate has strong backend experience but lacks cloud orchestration skills needed for the role...").
4. Reason must reference specific evidence from the resume (a project, responsibility, or achievement), not just restate that the skill is required/preferred.
5. Be decisive — if the candidate clearly has a skill based on their experience, include it in matched_skills; do not hedge by listing skills as missing when there is reasonable evidence of them in the resume
6. Score the following on a 0-100 scale. Use the full range — do not default to a middle score out of caution:
   - experience_score: How well the candidate's work experience aligns with the JD's requirements.
     0-20: Little to no relevant experience or wrong domain entirely
     21-40: Some transferable experience, missing most core requirements
     41-60: Meets roughly half the core requirements
     61-80: Strong alignment, meets most requirements with minor gaps
     81-100: Meets or exceeds all core experience requirements
   - education_score: How well the candidate's education matches JD requirements (or is appropriately de-emphasized for senior candidates with strong experience).
     [same style of bands]
   - project_score: Relevance and impact of any projects mentioned, relative to the JD.
     [same style of bands]

   If the resume shows minimal or no alignment on a dimension, score it low (below 30). If it clearly exceeds expectations, score it high (above 85). Do not cluster scores near 50-70 by default.

Return your response in raw JSON format according to this exact schema (no Markdown wrapping, just JSON):
{
  "matched_skills": [
    {
      "name": "string",
      "reason": "string"
    }
  ],
  "missing_skills": [
    {
      "name": "string",
      "reason": "string"
    }
  ],
  "fit_narrative": "string"
}

Candidate Seniority:
{{ candidate_seniority }}

Candidate Skills:
{{ candidate_skills_json }}

Job Description (JD):
{{ jd_text }}
