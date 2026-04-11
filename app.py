from flask import Flask, render_template, request
from analyzer import analyze_resume, extract_text_from_file

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    """
    Main route for the app.

    GET:
        Show the form.

    POST:
        Analyze pasted/uploaded resume against the job description.
        Keep the text in the form after submit.
    """
    results = None
    resume_text_value = ""
    job_text_value = ""

    if request.method == "POST":
        pasted_resume_text = request.form.get("resume_text", "").strip()
        job_text = request.form.get("job_text", "").strip()
        resume_file = request.files.get("resume_file")

        resume_text = pasted_resume_text

        if resume_file and resume_file.filename:
            file_text = extract_text_from_file(resume_file)
            if file_text:
                resume_text = file_text

        resume_text_value = resume_text
        job_text_value = job_text

        if resume_text and job_text:
            results = analyze_resume(resume_text, job_text)

    return render_template(
        "index.html",
        results=results,
        resume_text=resume_text_value,
        job_text=job_text_value
    )


if __name__ == "__main__":
    app.run(debug=True)