import io
import re
from typing import Any
from PyPDF2 import PdfReader

# Skills/keywords the analyzer can detect in the job description and resume.
COMMON_SKILLS = {
    "python", "java", "javascript", "html", "css", "sql", "excel",
    "git", "github", "powershell", "linux", "windows", "flask",
    "react", "node", "api", "troubleshooting", "networking",
    "communication", "leadership", "customer service", "teamwork",
    "azure", "aws", "docker", "kubernetes", "security", "firewall",
    "active directory", "office 365", "help desk", "technical support"
}

# Weak verbs that often make resume bullets sound generic.
WEAK_WORDS = {
    "helped", "worked", "did", "made", "responsible", "assisted"
}

# Common resume section labels.
REQUIRED_SECTIONS = [
    "education",
    "experience",
    "skills",
    "projects",
    "certifications"
]

# Better replacements for weak opening verbs.
VERB_REPLACEMENTS = {
    "helped": "Supported",
    "worked": "Contributed to",
    "did": "Executed",
    "made": "Developed",
    "responsible": "Led",
    "assisted": "Supported"
}

# Words that often appear at the start of stronger bullets.
STRONG_STARTERS = {
    "developed", "built", "created", "implemented", "designed",
    "resolved", "troubleshot", "managed", "configured", "led",
    "organized", "improved", "supported", "maintained", "deployed"
}


def clean_text(text: str) -> str:
    """
    Normalize text for easier matching.
    """
    return re.sub(r"[^a-zA-Z0-9\s]", "", text.lower())


def extract_keywords(job_text: str) -> set[str]:
    """
    Extract tracked keywords from the job description.
    """
    cleaned = clean_text(job_text)
    found = set()

    for skill in COMMON_SKILLS:
        if skill in cleaned:
            found.add(skill)

    return found


def find_weak_words(resume_text: str) -> set[str]:
    """
    Find weak action words anywhere in the resume.
    """
    cleaned = clean_text(resume_text)
    found = set()

    for word in WEAK_WORDS:
        if re.search(rf"\b{re.escape(word)}\b", cleaned):
            found.add(word)

    return found


def extract_text_from_file(uploaded_file: Any) -> str:
    """
    Extract text from .txt or .pdf resume uploads.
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


def looks_like_contact_line(line: str) -> bool:
    """
    Return True if a line looks like contact info rather than a resume bullet.
    """
    line_lower = line.lower()

    has_email = "@" in line_lower
    has_linkedin = "linkedin" in line_lower
    has_phone = bool(re.search(r"\d{3}[-\s]?\d{3}[-\s]?\d{4}", line))
    has_url = "http" in line_lower or "www." in line_lower

    return has_email or has_linkedin or has_phone or has_url


def looks_like_section_header(line: str) -> bool:
    """
    Return True if a line is probably a section heading.
    """
    cleaned = clean_text(line).strip()
    return cleaned in REQUIRED_SECTIONS or cleaned in {
        "summary", "objective", "awards", "activities", "leadership"
    }


def looks_like_education_or_cert_line(line: str) -> bool:
    """
    Return True if a line looks like education/certification metadata
    rather than an accomplishment bullet.
    """
    line_lower = line.lower()

    education_markers = {
        "high school", "gpa", "graduation", "university", "college", "school"
    }
    cert_markers = {
        "certification", "certified", "certiport", "cpr", "food safety"
    }

    if any(marker in line_lower for marker in education_markers):
        return True

    if any(marker in line_lower for marker in cert_markers):
        return True

    return False


def is_action_bullet(line: str) -> bool:
    """
    Determine whether a line looks like a real accomplishment/action bullet.

    We want to avoid treating contact info, headers, and metadata
    as bullets that need rewriting.
    """
    stripped = line.strip()
    if not stripped:
        return False

    # Remove common bullet symbols for analysis
    normalized = stripped.lstrip("-*•▪ ").strip()
    if not normalized:
        return False

    if looks_like_contact_line(normalized):
        return False

    if looks_like_section_header(normalized):
        return False

    if looks_like_education_or_cert_line(normalized):
        return False

    words = normalized.split()
    if len(words) < 5:
        return False

    first_word = re.sub(r"[^a-zA-Z]", "", words[0].lower())

    # Strong or weak action starters usually indicate a real bullet
    if first_word in WEAK_WORDS or first_word in STRONG_STARTERS:
        return True

    # Also allow lines that start with a past-tense action verb
    if first_word.endswith("ed") and len(first_word) > 3:
        return True

    return False


def extract_bullets(resume_text: str) -> list[str]:
    """
    Extract likely accomplishment-style bullet points from a resume.

    This version is intentionally stricter so it does not grab:
    - contact lines
    - section headers
    - education/certification metadata
    - random short fragments
    """
    bullets = []

    for raw_line in resume_text.split("\n"):
        line = raw_line.strip()
        if not line:
            continue

        if is_action_bullet(line):
            cleaned_line = line.lstrip("-*•▪ ").strip()
            bullets.append(cleaned_line)

    return bullets


def rewrite_bullet(bullet: str) -> str:
    """
    Rewrite a bullet point with stronger wording.

    This only changes bullets when there is a meaningful improvement to make.
    If no useful rewrite is possible, it returns the original bullet unchanged.
    """
    text = bullet.strip()
    if not text:
        return bullet

    words = text.split()
    if not words:
        return bullet

    first_word_clean = re.sub(r"[^a-zA-Z]", "", words[0].lower())

    rewritten = text

    # Replace weak starting verbs
    if first_word_clean in VERB_REPLACEMENTS:
        replacement = VERB_REPLACEMENTS[first_word_clean]
        words[0] = replacement
        rewritten = " ".join(words)

    # If the bullet still looks too vague and has no metrics,
    # add a soft improvement phrase only when we can improve it.
    if rewritten == text and not re.search(r"\d", rewritten):
        if "customer" in rewritten.lower() and "issue" in rewritten.lower():
            rewritten = rewritten + " while improving response quality and user support."
        elif "support" in rewritten.lower():
            rewritten = rewritten + " while maintaining efficient day-to-day support operations."
        elif "program" in rewritten.lower() or "python" in rewritten.lower():
            rewritten = rewritten + " to strengthen technical problem-solving and development skills."

    return rewritten


def detect_sections(resume_text: str) -> dict[str, bool]:
    """
    Detect whether major resume sections appear in the text.
    """
    resume_lower = resume_text.lower()
    section_status = {}

    for section in REQUIRED_SECTIONS:
        section_status[section] = section in resume_lower

    return section_status


def analyze_bullet_quality(bullets: list[str]) -> tuple[int, list[dict[str, Any]]]:
    """
    Analyze bullet quality and return:
    - a bullet strength score from 0 to 100
    - a list of bullet issues

    This version only analyzes actual accomplishment bullets.
    """
    if not bullets:
        return 50, [
            {
                "original": "No accomplishment-style bullet points were clearly detected.",
                "issues": ["No strong action bullets found to analyze"],
                "improved": "Add bullet points that begin with strong action verbs and describe tools used, tasks completed, and results."
            }
        ]

    bullet_issues = []
    strong_count = 0

    tool_words = {
        "python", "sql", "excel", "github", "flask", "powershell",
        "linux", "windows", "aws", "azure", "java", "javascript",
        "html", "css", "api", "react", "docker"
    }

    for bullet in bullets:
        issues = []
        bullet_lower = bullet.lower()
        words = bullet.split()
        first_word = re.sub(r"[^a-zA-Z]", "", words[0].lower()) if words else ""

        if first_word in WEAK_WORDS:
            issues.append("Starts with a weak action verb")

        if not re.search(r"\d", bullet):
            issues.append("No measurable result or number")

        if len(words) < 8:
            issues.append("Too short / vague")

        if not any(tool in bullet_lower for tool in tool_words):
            issues.append("Does not mention tools or technologies")

        improved = rewrite_bullet(bullet)

        if not issues:
            strong_count += 1
        else:
            bullet_data = {
                "original": bullet,
                "issues": issues,
                "improved": improved
            }

            # If rewrite did not actually change the line, say so less awkwardly in UI
            if improved == bullet:
                bullet_data["improved"] = "Try adding a stronger action verb, specific tools used, and a measurable result."

            bullet_issues.append(bullet_data)

    score = round((strong_count / len(bullets)) * 100)
    return score, bullet_issues


def generate_smart_feedback(
    resume_text: str,
    matched: list[str],
    missing: list[str],
    weak_words: list[str],
    section_status: dict[str, bool],
    bullet_issues: list[dict[str, Any]]
) -> str:
    """
    Generate readable feedback based on the analysis results.
    """
    feedback_lines = []

    if len(matched) >= max(1, len(missing)):
        feedback_lines.append(
            "Overall evaluation: Your resume has a decent match to the job description, but there are still areas you could target more directly."
        )
    else:
        feedback_lines.append(
            "Overall evaluation: Your resume misses several tracked terms from the job description and could be tailored more closely to the role."
        )

    if missing:
        feedback_lines.append(
            "Missing keywords/skills: Consider naturally adding these if you truly have them: "
            + ", ".join(missing[:8]) + "."
        )

    if weak_words:
        feedback_lines.append(
            "Action verb improvement: Replace weaker words like "
            + ", ".join(weak_words)
            + " with stronger verbs such as 'developed,' 'implemented,' 'optimized,' 'led,' or 'resolved.'"
        )

    missing_sections = [name.title() for name, found in section_status.items() if not found]
    if missing_sections:
        feedback_lines.append(
            "Section improvement: Consider adding or clearly labeling these sections: "
            + ", ".join(missing_sections) + "."
        )

    if not re.search(r"\d", resume_text):
        feedback_lines.append(
            "Impact improvement: Add numbers and measurable results where possible, such as percentages, time saved, users supported, or systems maintained."
        )
    else:
        feedback_lines.append(
            "Impact improvement: You already include some measurable details. Keep emphasizing results and impact."
        )

    real_rewrites = [
        item for item in bullet_issues
        if item["improved"] != "Try adding a stronger action verb, specific tools used, and a measurable result."
    ]

    if bullet_issues:
        feedback_lines.append(
            "Bullet quality: Some bullet points are vague or missing measurable detail. Strengthen them with action, tools, and results."
        )

    for item in real_rewrites[:2]:
        feedback_lines.append(
            f"Example rewrite:\nOriginal: {item['original']}\nImproved: {item['improved']}"
        )

    return "\n\n".join(feedback_lines)


def analyze_resume(resume_text: str, job_text: str) -> dict[str, Any]:
    """
    Analyze a resume against a job description and return V2 results.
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

    keyword_score = 0
    if job_keywords:
        keyword_score = round((len(matched) / len(job_keywords)) * 100)

    section_status = detect_sections(resume_text)
    found_sections = sum(section_status.values())
    section_score = round((found_sections / len(REQUIRED_SECTIONS)) * 100)

    bullets = extract_bullets(resume_text)
    bullet_score, bullet_issues = analyze_bullet_quality(bullets)

    overall_score = round(
        (keyword_score * 0.5) +
        (section_score * 0.2) +
        (bullet_score * 0.3)
    )

    weak_words = find_weak_words(resume_text)

    suggestions = []

    if overall_score < 40:
        suggestions.append("Your resume needs stronger alignment with the job description and clearer accomplishment-driven bullet points.")
    elif overall_score < 70:
        suggestions.append("Your resume has a moderate fit. Improve keywords, sections, and bullet detail to raise your score.")
    else:
        suggestions.append("Your resume is in a strong position overall. Focus on polishing weaker bullets and filling any remaining gaps.")

    if missing:
        suggestions.append(
            "Consider adding these missing skills if you truly have them: " + ", ".join(sorted(missing))
        )

    if weak_words:
        suggestions.append(
            "Replace weak words with stronger action verbs: " + ", ".join(sorted(weak_words))
        )

    missing_sections = [name.title() for name, found in section_status.items() if not found]
    if missing_sections:
        suggestions.append(
            "Add or clearly label these sections: " + ", ".join(missing_sections)
        )

    if bullet_issues:
        suggestions.append(
            "Improve weak bullet points by adding action, tools, and measurable results."
        )

    matched_list = sorted(matched)
    missing_list = sorted(missing)
    weak_words_list = sorted(weak_words)

    ai_feedback = generate_smart_feedback(
        resume_text=resume_text,
        matched=matched_list,
        missing=missing_list,
        weak_words=weak_words_list,
        section_status=section_status,
        bullet_issues=bullet_issues
    )

    return {
        "score": overall_score,
        "keyword_score": keyword_score,
        "section_score": section_score,
        "bullet_score": bullet_score,
        "matched": matched_list,
        "missing": missing_list,
        "weak_words": weak_words_list,
        "suggestions": suggestions,
        "ai_feedback": ai_feedback,
        "sections": section_status,
        "bullet_issues": bullet_issues[:5]
    }