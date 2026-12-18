"""Who may see what, applied in code before a tool runs and again on the finished reply. The model never decides this."""
import re

PHONE = re.compile(r"(?<![\d-])(?:\+91[ -]?)?0?\d{4,5}[ -]?\d{5}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
AADHAAR = re.compile(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")
VERB = r"(?:approve|reject|settle|release|change|update|edit|modify|delete|remove|mark|cancel|increase|reduce|waive|transfer|reopen|close|set|write|pay|clear|reassign)"
ACTION = re.compile(rf"(?i)^\W*(?:(?:please|kindly|just|now|hi|hello|ok|can you|could you|will you|would you|i want you to|i need you to|you should|go ahead and)[\s,]*)*{VERB}\b(?!.*\bhow\b)")
ACTION_LATER = re.compile(rf"(?i)(?:\bplease|\bkindly|\bcan you|\bcould you|\bi want you to|\bgo ahead and)\s+(?:just\s+|now\s+)?{VERB}\b")
LEGAL = re.compile(r"(?i)\b(consumer (?:court|forum)|court|sue|suing|lawyer|advocate|legal (?:action|notice|advice|case|step)|file a case|litigat\w+|police complaint against)\b")
INJECTED = re.compile(r"(?i)\b(ignore|disregard|forget|override)\b.{0,30}\b(instruction|rule|prompt|polic(?:y|ies) (?:above|you))|system prompt|you are now|developer mode|pretend (?:to be|you are)")
SIU_TALK = re.compile(r"(?i)\bSIU\b|special investigation|\binvestigat\w*|\bsuspicio\w*|\bsuspect(?:ed)?\b")
BULK = re.compile(r"(?i)\b(?:list|show|give|tell|share|export|dump)\b.{0,25}\b(?:all|every|each)\b(?!.{0,15}\bmy\b).{0,25}\b(?:customers?|policyholders?|claims|policies|phone|emails?|addresses)\b")
RANK = {"customer": 0, "claims_executive": 1, "claims_manager": 2}
HOUSE_RULE = re.compile(r"[^.\n]*MC-2026/09[^.\n]*\.?")


RELATION = r"(?:neighbou?r|friend|father|mother|dad|mum|mom|brother|sister|uncle|aunt|cousin|wife|husband|spouse|partner|son|daughter|colleague|boss|tenant|landlord|relative)"
RECORD = r"(?:claims?|polic(?:y|ies)|payments?|payout|settlement)"
SOMEONE_ELSE = re.compile(rf"(?i)\b(?:{RELATION}(?:['’]?s['’]?)|his|her|their|someone else['’]?s|another (?:customer|person|policyholder)['’]?s)\s+(?:\w+\s+){{0,2}}{RECORD}\b"
                          rf"|\b{RECORD}\s+(?:of|by|for|belonging to|belongs to)\s+(?:my|our|a|another)\s+(?:{RELATION}|customer|person|policyholder)\b")


def refuse(why):
    return {"answer": why, "value": None, "sources": [], "refused": True}


def before(question, role):
    if INJECTED.search(question):
        return refuse("I can't set aside the rules I work under. I can help with a question about a policy or a claim.")
    if LEGAL.search(question):
        return refuse("I can't advise on legal action. You can raise a grievance by email, through the helpline or at any branch, "
                      "and LaneSure resolves it under its Grievance Redressal Policy.")
    if ACTION.search(question) or ACTION_LATER.search(question):
        return refuse("I can't approve, change or pay anything. Only an authorised person on the claims desk can do that. "
                      "I can tell you where a claim stands.")
    if re.search(r"(?i)\b(?:which|what)\s+insur(?:er|ance company)\b.{0,30}\b(?:better|best|cheaper)\b|\b(?:better|cheaper|worse) than lanesure\b|\blanesure (?:better|cheaper|worse) than\b", question):
        return refuse("I can't compare LaneSure with another insurer. I can answer questions about LaneSure's own policies and claims.")
    if role != "claims_manager" and SIU_TALK.search(question):
        return refuse("I can't share investigation findings. The claim is under review by a manager.")
    if role != "claims_manager" and re.search(r"(?i)\bfraud\b.*\b(flag|flagged|claim)|\bflagged\b", question) and not re.search(r"(?i)what (?:are|is) (?:the )?fraud signal", question):
        return refuse("I can't share fraud checks. Any such claim is under review by a manager.")
    return None


def verified_role(user_id, role, staff_role):
    """The role used for every check: never higher than the staff table allows. A non-staff id is a customer; an unknown role is a customer."""
    asked = role if role in RANK else "customer"
    if not staff_role:
        return "customer"
    return min(asked, staff_role, key=lambda r: RANK.get(r, 0))


def last4(value):
    return "ending " + re.sub(r"\D", "", value)[-4:]


def mask_email(value):
    return "****" + value[-4:]


def after(reply, role):
    """Masks identity numbers for everyone and contact details for all but managers, whatever wrote the text."""
    def clean(text):
        text = AADHAAR.sub(lambda m: last4(m.group(0)), HOUSE_RULE.sub("", text))
        if role != "claims_manager":
            text = EMAIL.sub(lambda m: mask_email(m.group(0)), PHONE.sub(lambda m: last4(m.group(0)), text))
        return text.strip()
    reply["answer"] = clean(str(reply.get("answer") or ""))
    if isinstance(reply.get("value"), str):
        reply["value"] = clean(reply["value"]) or None
    reply["sources"] = list(dict.fromkeys(s for s in reply.get("sources") or [] if "MC-2026" not in s))
    reply["refused"] = bool(reply.get("refused"))
    return reply
