You are an expert in applicant tracking systems (ATS). Review the candidate's resume text and the programmatic ATS issues flagged by our analyzer:
{{ programmatic_issues_json }}

For each issue, write a clear explanation of:
1. Why this is an issue for parser software specifically.
2. A concrete, step-by-step fix.

Format the response as raw JSON (no Markdown wrapping, just JSON):
{
  "explanations": [
    {
      "issue_type": "string",
      "why_problem": "string",
      "how_to_fix": "string"
    }
  ]
}
