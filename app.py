from flask import Flask, render_template, request
from analyzer import analyze_resume, extract_text_from_file

# Create the Flask application
app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    """
    Main route for the web app.

    GET:
        - Shows the homepage with the form.

    POST:
        - Reads pasted resume text and/or uploaded file
        - Reads the job description
        - Sends the text to the analyzer
        - Displays the results on the page
    """
    results = None

    if request.method == "POST":
        # Get pasted resume text from the form
        pasted_resume_text = request.form.get("resume_text", "").strip()

        # Get job description text from the form
        job_text = request.form.get("job_text", "").strip()

        # Get uploaded file from the form, if one was provided
        resume_file = request.files.get("resume_file")

        # Default to the pasted resume text
        resume_text = pasted_resume_text

        # If the user uploaded a file, try extracting text from it
        # If extraction works, use the file text instead of the pasted text
        if resume_file and resume_file.filename:
            file_text = extract_text_from_file(resume_file)
            if file_text:
                resume_text = file_text

        # Only analyze if both resume text and job description exist
        if resume_text and job_text:
            results = analyze_resume(resume_text, job_text)

    # Render the page and pass results to the HTML template
    return render_template("index.html", results=results)


if __name__ == "__main__":
    # Run the app in debug mode for development
    app.run(debug=True)