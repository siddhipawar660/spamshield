"""Hybrid spam detector: TF-IDF + Naive Bayes (ML) combined with rule-based signals."""
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

SPAM = [
    "Congratulations! You have won a free iPhone. Click here to claim now",
    "URGENT: your bank account is suspended. Verify your password immediately",
    "Win cash prize $1000 now!!! Reply YES to claim your reward",
    "Free entry in our weekly lottery. Text WIN to 80085 to enter",
    "You are selected for a limited time offer. Buy now and get 90% discount",
    "Your package could not be delivered. Pay the fee at http://track-parcel.xyz",
    "Earn money from home! No experience needed. Click the link to start",
    "Dear customer, your account will be blocked. Update KYC now at this link",
    "Claim your free gift card today. Act now, offer expires tonight",
    "Cheap meds online, no prescription needed. Order now with huge discount",
    "Lowest loan rates guaranteed. Get approved instantly, no credit check",
    "You have been chosen as the lucky winner of a million dollar lottery",
    "Hot singles in your area want to meet you. Click here",
    "Final notice: unpaid invoice. Open the attachment to avoid legal action",
    "Make $5000 a week with this secret crypto trick. Join now",
    "Exclusive deal just for you! Free trial, cancel anytime, click to subscribe",
]
HAM = [
    "Hey, are we still meeting for lunch tomorrow at 1?",
    "Please find attached the notes from today's class meeting",
    "Can you send me the assignment deadline when you get a chance?",
    "Happy birthday! Hope you have a wonderful day with your family",
    "I will reach home by 8 pm, keep the dinner ready",
    "The project presentation is scheduled for Monday morning",
    "Thanks for your help yesterday, I really appreciate it",
    "Don't forget to bring your laptop for the lab session",
    "Reminder: team call at 4 pm today, agenda is in the shared doc",
    "Mom called, please call her back when you are free",
    "Let me know if you need anything from the market",
    "Your order has been shipped and will arrive on Friday",
    "Good morning! Did you finish the homework for chemistry?",
    "See you at the library after college, I'll save you a seat",
    "Here is the report you asked for. Let me know your feedback",
    "Thanks for registering. Your class starts next week at 10 am",
]

RULES = [
    (r"\b(free|win|winner|won|prize|lottery|reward|gift card|cash)\b", 0.25, "Prize / free-offer wording"),
    (r"\b(urgent|immediately|act now|final notice|expires?|limited time)\b", 0.20, "Urgency pressure"),
    (r"https?://|www\.|bit\.ly|click (here|the link)", 0.25, "Suspicious link"),
    (r"\b(password|otp|kyc|verify|account (is )?(suspended|blocked)|bank)\b", 0.25, "Asks for sensitive info"),
    (r"[$₹€]\s?\d+|\b\d+\s?% (off|discount)", 0.15, "Money / discount claims"),
    (r"!{2,}", 0.10, "Excessive exclamation marks"),
    (r"\b[A-Z]{4,}\b.*\b[A-Z]{4,}\b", 0.10, "Too many ALL-CAPS words"),
]


class SpamModel:
    def __init__(self):
        self.pipe = make_pipeline(
            TfidfVectorizer(lowercase=True, ngram_range=(1, 2), stop_words="english"),
            MultinomialNB(alpha=0.5),
        )
        self.pipe.fit(SPAM + HAM, [1] * len(SPAM) + [0] * len(HAM))

    def predict(self, text):
        ml = float(self.pipe.predict_proba([text])[0][1])
        score, reasons = 0.0, []
        for pattern, weight, label in RULES:
            if re.search(pattern, text, re.I if label != "Too many ALL-CAPS words" else 0):
                score += weight
                reasons.append(label)
        score = min(score, 1.0)
        p = min(1.0, 0.5 * ml + 0.5 * score + (0.15 if score >= 0.5 else 0))
        is_spam = p >= 0.40
        confidence = round((p if is_spam else 1 - p) * 100, 2)
        if not reasons:
            reasons = ["No spam patterns found"] if not is_spam else ["Text resembles known spam messages"]
        return {"is_spam": is_spam, "confidence": confidence, "reasons": reasons}
