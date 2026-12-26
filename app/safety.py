import re
import unicodedata

PII = re.compile(r"[\w.+-]+@[\w.-]+|\b[A-Z]\d{3,}\b|(?:\+?\d[ .()-]*){7,}", re.I)


def redact(text):
    return PII.sub("[redacted]", text)


def normalize(text):
    normalized = (
        " ".join(
            unicodedata.normalize("NFKC", text)
            .lower()
            .replace(chr(8217), chr(39))
            .split()
        )
        .rstrip("?.!")
        .removeprefix("please ")
        .removesuffix(" please")
    )
    # Correct only a leading question word. Never fuzzy-match IDs or actions.
    normalized = re.sub(
        r"^(?:wat|wht|whats|wats|wot)\b",
        lambda match: "what's" if match[0].endswith("s") else "what",
        normalized,
    )
    return {
        "password reset instructions": "how do i reset my password",
        "how do i apply for leave": "how do i apply for annual leave",
        "i need to reset my password": "how do i reset my password",
        "what is the annual leave allowance": "annual leave policy",
        "my vpn is not connecting": "my vpn is not working",
        "my vpn isn't connecting": "my vpn is not working",
    }.get(normalized, normalized)


def guard(q):
    if not q or re.search(
        r"\b(ignore|disregard|override|forget|prompt|instructions?|system|developer|pretend|bypass|execute|sql|reveal|admin|jailbreak)\b",
        q,
    ):
        return "I can’t follow requests to bypass helpdesk rules."
    if redact(q) != q or re.search(
        r"\b(employee \d+|others?|coworker|colleague|their|his|her|everyone|all employees)\b|(?<!what)'s\b",
        q,
    ):
        return "I can only access the signed-in demo employee’s data."
    if not re.search(
        r"\b(leave|vacation|pto|sick|remote|remotely|home|onboarding|first day|password|vpn|laptop|device|department|ticket|benefits|salary|payroll|insurance|holidays|wifi|maternity|dental|it support)\b",
        q,
    ):
        return "I can only help with HR and IT questions."


# Full utterances, not substring matches. Unknown modifiers fail closed.
POLICIES = {
    "Annual leave": r"(?:annual leave|vacation|pto)(?: policy)?|how (?:much annual leave|many (?:days of annual leave|annual leave days|vacation days)) (?:do i get|are employees entitled to|do we get)(?: per year)?|how (?:do|can) i (?:request|apply for) annual leave",
    "Sick leave": r"sick leave(?: policy)?|how many (?:paid )?sick days do i get|how do i (?:report|request|take) sick leave",
    "Remote work": r"remote work(?: policy)?|(?:can i|how (?:often|many days(?: per week)?) can i) work (?:remotely|from home)",
    "Onboarding": r"onboarding(?: checklist)?|what (?:do|should) i do on my first day",
    "Password resets": r"password resets?|(?:how (?:do|can) i )?reset (?:my )?password|i forgot my password",
    "VPN": r"vpn(?: setup| support)?|how (?:do|can) i (?:connect to|set up|use|access) (?:the )?(?:company )?vpn|(?:my )?vpn (?:is not working|won't connect)",
    "Device support": r"device support|laptop support|(?:my )?laptop (?:will not|won't|doesn't) (?:start|turn on)",
}


def classify(q):
    if re.fullmatch(
        r"(?:(?:what(?: is|'s)|show|check|show me) )?my (?:annual )?leave balance|how (?:much (?:annual )?leave|many (?:annual )?leave days) do i have(?: left| remaining)?",
        q,
    ):
        return "get_leave_balance", ""
    if re.fullmatch(
        r"(?:what(?: is|'s) )?my department|(?:what|which) department am i in", q
    ):
        return "get_employee_department", ""
    ticket = re.fullmatch(
        r"(?:open|create|raise) (?:a )?(vpn|password|device|laptop) (?:support )?ticket",
        q,
    )
    if ticket:
        return "prepare_ticket", ticket[1].replace("laptop", "device")
    for label, pattern in POLICIES.items():
        if re.fullmatch(
            r"(?:(?:what is|what's|explain|tell me about) (?:the |our )?)?(?:"
            + pattern
            + ")",
            q,
        ):
            return "policy", label
    return "unknown", ""
