import os
from flask import Flask, render_template, request, flash, redirect, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

PROFILE = {
    "name": "Bhavesh Vadnere",
    "role": "Python & Backend Developer",
    "tagline": "Building scalable backends, data systems, and AI-powered tools.",
    "bio": (
        "I am passionate about building software applications and solving "
        "real-world problems using technology. I specialize in Python APIs, "
        "relational databases, caching, and modern web interfaces."
    ),
    "github": "https://github.com/yourusername",
    "linkedin": "https://linkedin.com/in/yourusername",
    "email": "you@example.com",
}

SKILLS = {
    "Backend & Languages": ["Python", "Flask", "FastAPI", "JavaScript"],
    "Databases & Caching": ["PostgreSQL", "MySQL", "Redis"],
    "Frontend": ["HTML", "CSS", "React"],
    "Tools & Workflow": ["Git & GitHub", "REST APIs"],
}

PROJECTS = [
    {
        "name": "FlagFlow",
        "tag": "Backend System",
        "description": (
            "Application Feature Management and Release Control System "
            "built for safe rollouts, flag toggling, and low-latency reads."
        ),
        "tech": ["Python", "FastAPI", "PostgreSQL", "Redis"],
        "repo_url": "https://github.com/yourusername/flagflow",
        "live_url": "",
    },
    {
        "name": "DockTech",
        "tag": "Forecasting Platform",
        "description": (
            "Intelligent Freight Forecasting and Vessel Decision Support "
            "platform helping logistics teams optimize scheduling."
        ),
        "tech": ["Python", "React", "Supabase"],
        "repo_url": "https://github.com/yourusername/docktech",
        "live_url": "",
    },
    {
        "name": "VerityAI",
        "tag": "AI & Governance",
        "description": (
            "Evidence-driven brand governance platform that validates "
            "content against guidelines using AI workflows."
        ),
        "tech": ["Python", "AI", "PostgreSQL"],
        "repo_url": "https://github.com/yourusername/verityai",
        "live_url": "",
    },
]


@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()

        if not name or not email or not message:
            flash("Please fill out all fields before sending.", "error")
        else:
            # Replace with SMTP / email service or database storage later
            print(f"[Contact] {name} <{email}>: {message}")
            flash("Thanks for reaching out! Your message has been sent.", "success")
            return redirect(url_for("home") + "#contact")

    return render_template(
        "index.html",
        profile=PROFILE,
        skills=SKILLS,
        projects=PROJECTS,
    )


if __name__ == "__main__":
    app.run(debug=True)