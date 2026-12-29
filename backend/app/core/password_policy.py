"""Password complexity checks used during registration and reset."""


def validate_password_strength(password: str) -> list[str]:
    issues: list[str] = []
    if len(password) < 8:
        issues.append("Password must be at least 8 characters long")
    if not any(c.isdigit() for c in password):
        issues.append("Password should contain at least one digit")
    if not any(c.isalpha() for c in password):
        issues.append("Password should contain at least one letter")
    return issues
