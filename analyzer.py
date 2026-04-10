import io
import re
from typing import Any
from PyPDF2 import PdfReader

# A built-in set of common skills/keywords that the analyzer looks for
# when comparing a resume to a job description.
COMMON_SKILLS = {
    "python", "java", "javascript", "html", "css", "sql", "excel",
    "git", "github", "powershell", "linux", "windows", "flask",
    "react", "node", "api", "troubleshooting", "networking",
    "communication", "leadership", "customer service", "teamwork",
    "azure", "aws", "docker", "kubernetes", "security", "firewall",
    "active directory", "office 365", "help desk", "technical support"
}

# Weak verbs that often make resume bullet points sound less impressive.
WEAK_WORDS = {
    "helped", "worked", "did", "made", "responsible", "assisted"
}


def clean_text(text: str) -> str:
    """
    Normalize text for easier matching.

    This function:
    - converts text to lowercase
    - removes punctuation/special characters
    - keeps only letters, numbers, and spaces

    Args:
        text: Raw input text.

    Returns:
        Cleaned lowercase text.
    """
    return re.sub(r"[^a-zA-Z0-9\s]", "", text.lower())


def extract_keywords(job_text: str) -> set[str]:
    """
    Extract known skill keywords from the job description.

    This checks whether any items from COMMON_SKILLS appear in the job text.

    Args:
        job_text: Job description text.

    Returns:
        A set of matching keywords found in the job description.
    """
    cleaned = clean_text(job_text)
    found = set()

    for skill in COMMON_SKILLS:
        if skill in cleaned:
            found.add(skill)

    return found


def find_weak_words(resume_text: str) -> set[str]:
    """
    Find weak action words used anywhere in the resume text.

    Args:
        resume_text: Resume text.

    Returns:
        A set of weak words found in the resume.
    """
    cleaned = clean_text(resume_text)
    found = set()

    for word in WEAK_WORDS:
        if word in cleaned:
            found.add(word)

    return found


def extract_text_from_file(uploaded_file: Any) -> str:
    """
    Extract text from an uploaded .txt or .pdf file.

    Supported file types:
    - .txt
    - .pdf

    Notes:
    - Text-based PDFs usually work fine.
    - Scanned PDFs may extract poorly because they are image-based.

    Args:
        uploaded_file: A file object from Flask request.files.

    Returns:
        Extracted text as a string.
        Returns an empty string if the file type is unsupported or extraction fails.
    """
    if not uploaded_file or not uploaded_file.filename:
        return ""

    filename = uploaded_file.filename.lower()

    try:
        if filename.endswith(".txt"):
            return uploaded_file.read().decode("utf-8", errors="ignore")

        if filename.endswith(".pdf"):
            file_bytes = uploaded_file.read()
            reader = PdfReader(io.BytesIO(file_bytes))
            text_parts = []

            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

            return "\n".join(text_parts)

    except Exception:
        return ""

    return ""


def extract_bullets(resume_text: str) -> list[str]:
    """
    Extract likely bullet points from a resume.

    This function splits the resume into lines and keeps lines that:
    - start with common bullet markers like '-', '*', or '•'
    - OR look like short resume-style lines

    Args:
        resume_text: Resume text.

    Returns:
        A list of likely bullet points or bullet-like lines.
    """
    lines = resume_text.split("\n")
    bullets = []

    for line in lines:
        line = line.strip()

        if not line:
            continue

        # Common bullet formats
        if line.startswith(("-", "*", "•")):
            bullets.append(line.lstrip("-*• ").strip())
            continue

        # Include shorter resume-style lines, but avoid obvious section headers
        word_count = len(line.split())
        lower_line = line.lower()

        if (
            3 <= word_count <= 20
            and lower_line not in {"education", "experience", "skills", "projects", "certifications"}
        ):
            bullets.append(line)

    return bullets


def rewrite_bullet(bullet: str) -> str:
    """
    Rewrite a bullet point with stronger wording.

    This only performs a simple first-word replacement if the bullet starts
    with a weak action verb.

    Args:
        bullet: Original bullet point text.

    Returns:
        A lightly improved version of the bullet point.
    """
    replacements = {
        "helped": "Assisted in resolving",
        "worked": "Contributed to",
        "did": "Executed",
        "made": "Developed",
        "assisted": "Supported and resolved",
        "responsible": "Led"
    }

    words = bullet.split()

    if not words:
        return bullet

    first_word_clean = re.sub(r"[^a-zA-Z]", "", words[0].lower())

    if first_word_clean in replacements:
        words[0] = replacements[first_word_clean]

    return " ".join(words)


def generate_smart_feedback(
    resume_text: str,
    job_text: str,
    matched: list[str],
    missing: list[str],
    weak_words: list[str]
) -> str:
    """
    Generate smart, personalized feedback without using an external AI API.

    This feedback is based on:
    - keyword overlap
    - missing skills
    - weak verbs
    - missing sections
    - measurable achievements
    - actual bullet points from the user's resume

    Args:
        resume_text: Resume text.
        job_text: Job description text.
        matched: Skills found in both resume and job description.
        missing: Skills found in the job description but missing in the resume.
        weak_words: Weak words found in the resume.

    Returns:
        A multi-line feedback string.
    """
    feedback_lines = []

    # Overall evaluation
    if len(matched) >= max(1, len(missing)):
        feedback_lines.append(
            "Overall evaluation: Your resume shows a decent match to the job description, "
            "but there are still areas you could strengthen."
        )
    else:
        feedback_lines.append(
            "Overall evaluation: Your resume currently misses several important terms from the job description "
            "and could be better targeted to the role."
        )

    # Missing keyword feedback
    if missing:
        feedback_lines.append(
            "Missing keywords/skills: Consider naturally adding these if you truly have them: "
            + ", ".join(missing[:8]) + "."
        )
    else:
        feedback_lines.append(
            "Missing keywords/skills: Your resume appears to cover most of the key skills found in the job description."
        )

    # Weak word feedback
    if weak_words:
        feedback_lines.append(
            "Action verb improvement: Replace weaker words like "
            + ", ".join(weak_words)
            + " with stronger verbs such as 'developed,' 'implemented,' 'optimized,' 'led,' or 'resolved.'"
        )

    # Section checks
    resume_lower = resume_text.lower()

    if "skills" not in resume_lower:
        feedback_lines.append(
            "Section improvement: Add a dedicated Skills section so recruiters can quickly see your technical strengths."
        )

    if "project" not in resume_lower and "projects" not in resume_lower:
        feedback_lines.append(
            "Section improvement: Add a Projects section to show hands-on experience, especially for technical roles."
        )

    if "experience" not in resume_lower:
        feedback_lines.append(
            "Section improvement: Make sure your experience section is clearly labeled and easy to scan."
        )

    # Measurable impact check
    if not re.search(r"\d", resume_text):
        feedback_lines.append(
            "Impact improvement: Add numbers and measurable results where possible, such as percentages, time saved, tickets handled, or systems supported."
        )
    else:
        feedback_lines.append(
            "Impact improvement: You already include some measurable details. Keep emphasizing results and impact."
        )

    # Personalized bullet rewrites based on actual resume content
    bullets = extract_bullets(resume_text)
    rewritten_examples = []

    for bullet in bullets:
        first_word = bullet.split()[0].lower() if bullet.split() else ""
        first_word = re.sub(r"[^a-zA-Z]", "", first_word)

        if first_word in weak_words:
            improved = rewrite_bullet(bullet)
            if improved != bullet:
                rewritten_examples.append((bullet, improved))

    if rewritten_examples:
        feedback_lines.append("Improved bullet point examples based on your actual resume:")

        for original, improved in rewritten_examples[:2]:
            feedback_lines.append(f"Original: {original}\nImproved: {improved}")

    return "\n\n".join(feedback_lines)


def analyze_resume(resume_text: str, job_text: str) -> dict[str, Any]:
    """
    Analyze a resume against a job description.

    This function:
    - extracts job keywords
    - checks which keywords appear in the resume
    - calculates a simple match score
    - finds weak words
    - creates rule-based suggestions
    - creates personalized smart feedback

    Args:
        resume_text: Resume text.
        job_text: Job description text.

    Returns:
        A dictionary containing:
        - score
        - matched
        - missing
        - weak_words
        - suggestions
        - ai_feedback
    """
    resume_clean = clean_text(resume_text)
    job_keywords = extract_keywords(job_text)

    matched = set()
    missing = set()

    for keyword in job_keywords:
        if keyword in resume_clean:
            matched.add(keyword)
        else:
            missing.add(keyword)

    score = 0
    if len(job_keywords) > 0:
        score = round((len(matched) / len(job_keywords)) * 100)

    weak_words = find_weak_words(resume_text)

    suggestions = []

    if score < 40:
        suggestions.append(
            "Your resume matches only a small portion of the job description. Add more relevant skills and experiences."
        )
    elif score < 70:
        suggestions.append(
            "Your resume has a moderate match. Try adding more keywords from the job description naturally."
        )
    else:
        suggestions.append(
            "Your resume is a strong match for this job description."
        )

    if missing:
        suggestions.append(
            "Consider adding these missing skills if you truly have them: "
            + ", ".join(sorted(missing))
        )

    if weak_words:
        suggestions.append(
            "Replace weak words with stronger action verbs: "
            + ", ".join(sorted(weak_words))
        )

    if "projects" not in resume_clean and "project" not in resume_clean:
        suggestions.append(
            "Consider adding a Projects section, especially for technical roles."
        )

    if "skills" not in resume_clean:
        suggestions.append(
            "Consider adding a Skills section for quick keyword visibility."
        )

    if not re.search(r"\d", resume_text):
        suggestions.append(
            "Add measurable results using numbers, percentages, or time savings to make your achievements stronger."
        )

    matched_list = sorted(matched)
    missing_list = sorted(missing)
    weak_words_list = sorted(weak_words)

    ai_feedback = generate_smart_feedback(
        resume_text=resume_text,
        job_text=job_text,
        matched=matched_list,
        missing=missing_list,
        weak_words=weak_words_list
    )

    return {
        "score": score,
        "matched": matched_list,
        "missing": missing_list,
        "weak_words": weak_words_list,
        "suggestions": suggestions,
        "ai_feedback": ai_feedback
    }