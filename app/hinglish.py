"""Code-written replies in Hinglish, when the user writes in Hinglish."""
import re

MARKERS = re.compile(r"\b(hai|hain|kya|kuch+|mujhe|chahiye|nahin?|haan|karo|karna|kar|wala|khana|"
                     r"accha|achha|teekha|tika|bina|isko|batao|dikhao|meetha|pehla|pahla)\b", re.I)
NEUTRAL = re.compile(r"(\d+|yes|no|ok|okay)[.! ]*", re.I)  # keeps the language in use

PHRASES = [
    (r"Shall I place the order\? \(yes/no\)", "Order kar doon? (haan/nahi)"),
    (r"Your cart from (.+?):", r"\1 se aapka cart:"),
    (r"Total (₹\d+), about (\d+) minutes\.", r"Total \1, lagbhag \2 minute."),
    (r"\(This is above your usual budget\.\)", "(Yeh aapke usual budget se zyada hai.)"),
    # The web app looks for "Order #N placed", so those words stay.
    (r"(Order #\d+ placed), total (₹\d+)\.", r"\1 ho gaya, total \2."),
    (r"Okay, I have not ordered anything\. Your cart is saved\.", "Theek hai, kuch order nahi kiya. Cart saved hai."),
    (r"Your cart is empty now\. What would you like\?", "Cart khaali kar diya. Ab kya chahiye?"),
    (r"Your cart is empty\. Which dish would you like\?", "Cart khaali hai. Kaunsi dish chahiye?"),
    (r"Or reply with a number to swap it:", "Ya badalne ke liye number bhejiye:"),
    (r"Here are some (.+?) options:", r"Yeh rahe kuch \1 options:"),
    (r"Reply with numbers or a dish name\. One order comes from one restaurant\. Nothing has been added yet\.",
     "Number ya dish ka naam bhejiye. Ek order ek hi restaurant se hota hai. Abhi kuch add nahi kiya."),
    (r"You could try:", "Yeh try kar sakte hain:"),
    (r"Reply with a number\.", "Number bhejiye."),
    (r"Your usual from (.+?): (.+?)\? \(yes/no\)", r"\1 se aapka usual: \2? (haan/nahi)"),
    (r"Your orders, newest first:", "Aapke orders, naye pehle:"),
    (r"Sure! What are you in the mood for: .+?\?", "Zaroor! Kya khaane ka mann hai: koi cuisine, spicy ya meetha, ya koi dish?"),
    (r"This is a large order: (₹\d+)\. Are you sure\? \(yes/no\)", r"Yeh bada order hai: \1. Pakka? (haan/nahi)"),
    (r"Genie is busy right now\. Please try again shortly\.", "Genie abhi busy hai. Thodi der baad try kijiye."),
    (r"Noted, I will avoid:", "Theek hai, inse bachaunga:"),
]


def is_hinglish(message: str, before: bool) -> bool:
    if NEUTRAL.fullmatch(message):
        return before
    return bool(MARKERS.search(message))


def translate(reply: str) -> str:
    for pattern, replacement in PHRASES:
        reply = re.sub(pattern, replacement, reply)
    return reply
